import os
import sys
from pathlib import Path
from abc import ABC, abstractmethod
from ..core.utils import BASE_DIR, get_venv_path, relpath, run_shell_command

class ToolEnvironment:
    def __init__(self, tool_name):
        self.tool_name = tool_name
        self.python_bin = get_venv_path(tool_name)
        self.env = os.environ.copy()
        self.setup_env()

    def setup_env(self):
        self.env["CUDA_VISIBLE_DEVICES"] = "0"
        
        if self.tool_name == "bindcraft":
            venv_lib = self.python_bin.parents[1] / "lib" / "python3.10" / "site-packages"
            self.env["PYROSETTA_DIR"] = relpath(venv_lib / "pyrosetta")
            self.env["PYTHONPATH"] = f"{relpath(BASE_DIR / 'tools' / 'BindCraft')}:{self.env.get('PYTHONPATH', '')}"
            self.env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
            self.env["JAX_PLATFORM_NAME"] = "gpu"
        
        elif self.tool_name == "pxdesign":
            px_dir = BASE_DIR / "tools" / "PXDesign"
            self.env["PYTHONPATH"] = f"{relpath(px_dir)}:{self.env.get('PYTHONPATH', '')}"
            self.env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"

    def get_env_with_gpu(self, gpu_id):
        env = self.env.copy()
        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
        env["PYTHONUNBUFFERED"] = "1"
        bin_dir = os.fspath(self.python_bin.parent)
        env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
        return env

class BaseRunner(ABC):
    def __init__(self, args):
        self.args = args
        self.tool_name = args.tool
        self.env_manager = ToolEnvironment(self.tool_name)
        self.output_dir = None
        
        # Load target preset
        from ..core.target import get_target_preset
        self.preset = get_target_preset(args.target)
        self.target_chains = self.preset["chains"] if self.preset else ["A"]
        self.hotspots = self.preset.get("hotspots", {}) if self.preset else {}
        self.binder_chain = "B"

    @abstractmethod
    def prepare_config(self):
        """Prepare tool-specific configuration files."""
        pass

    @abstractmethod
    def build_command(self):
        """Construct the shell command to run the tool."""
        pass

    def run_analysis(self, target_dir):
        """Run Rosetta analysis on generated structures."""
        analysis_script = BASE_DIR / "scripts" / "analyze_binder.py"
        python_bin = get_venv_path("bindcraft")
        
        filter_config = getattr(self.args, 'filter_config', None)
        if not filter_config:
            filter_config = BASE_DIR / "scripts" / "design_filters.yaml"

        analysis_cmd = (
            f"{relpath(python_bin)} -u {relpath(analysis_script)} "
            f"--dir {relpath(target_dir)} "
            f"--target-chains {','.join(self.target_chains)} "
            f"--binder-chain {self.binder_chain} "
            f"--filter-config {relpath(filter_config)} "
            f"--output {relpath(Path(target_dir) / 'rosetta_metrics.json')}"
        )
        return analysis_cmd

    def get_analysis_command(self):
        """Default analysis command generation."""
        return self.run_analysis(self.output_dir)

    def run(self):
        """Execute the full workflow: Prepare -> Run -> Analyze."""
        self.prepare_config()
        cmd = self.build_command()
        
        if self.args.run_rosetta_analysis:
            analysis_cmd = self.get_analysis_command()
            if analysis_cmd:
                cmd = f"{cmd} && {analysis_cmd}"
        
        if self.args.dry_run:
            print(f"[DRY-RUN] {self.tool_name.upper()} Command:\n{cmd}")
            return True
            
        return run_shell_command(
            cmd, 
            self.env_manager.get_env_with_gpu(self.args.gpu),
            self.tool_name,
            self.args.gpu,
            self.args.nohup,
            output_dir=self.output_dir
        )
