import yaml
import os
import shlex
from pathlib import Path
from .base import BaseRunner
from ..core.utils import BASE_DIR, EXAMPLE_DIR, get_venv_path, relpath

class PXDesignRunner(BaseRunner):
    def prepare_config(self):
        self.output_dir = self.resolve_output_dir()
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Load template
        template_path = EXAMPLE_DIR / "8tcg_pxdesign.yaml"
        with open(template_path, 'r') as f:
            config = yaml.safe_load(f)
            
        # Customize config based on args
        if self.args.target_file:
            config["target"]["file"] = str(Path(self.args.target_file).absolute())
            
            # Map chains from preset
            new_chains = {}
            for chain_id in self.target_chains:
                chain_info = {}
                if chain_id in self.hotspots:
                    chain_info["hotspots"] = self.hotspots[chain_id]
                else:
                    chain_info = "all" # Default for non-hotspot target chains
                new_chains[chain_id] = chain_info
            config["target"]["chains"] = new_chains
        
        # Parse length as integer (PXDesign doesn't support ranges)
        if "-" in self.args.length:
            lmin, lmax = self.args.length.split("-")
            config["binder_length"] = (int(lmin) + int(lmax)) // 2
        else:
            config["binder_length"] = int(self.args.length)

        self.config_path = Path(self.output_dir) / "pxdesign_input.yaml"
        with open(self.config_path, 'w') as f:
            yaml.dump(config, f)
            
    def build_command(self):
        px_bin = get_venv_path("pxdesign")
        cmd = (
            f"{relpath(px_bin)} pipeline --preset {self.args.px_preset} "
            f"-i {relpath(self.config_path)} "
            f"-o {relpath(self.output_dir)} "
            f"--N_sample {self.args.trajectories} "
            f"--N_step {self.args.px_n_step} "
            f"--N_max_runs {self.args.px_n_max_runs} "
            f"--dtype {self.args.px_dtype}"
        )
        return cmd

    def get_analysis_command(self):
        analysis_dir = Path(self.output_dir) / "global_run_0" / "pxdesign_input"
        analysis_cmd = (
            f"find {relpath(analysis_dir)} -name 'converted_pdbs' -type d | xargs -I {{}} "
            f"{self.run_analysis('{}')}"
        )
        return analysis_cmd

    def resolve_output_dir(self):
        from ..core.utils import OUTPUT_DIR, datetime
        if self.args.output_dir:
            return Path(self.args.output_dir)
        run_tag = datetime.datetime.now().strftime("run_%Y%m%d_%H%M%S")
        return OUTPUT_DIR / "pxdesign" / run_tag
