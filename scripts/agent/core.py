import os
import json
import yaml
import re
import subprocess
import datetime
import math
import shlex
from pathlib import Path
from collections import OrderedDict

# Default paths
BASE_DIR = Path(__file__).resolve().parents[2]
TOOLS_DIR = BASE_DIR / "tools"
EXAMPLE_DIR = BASE_DIR / "example"
OUTPUT_DIR = EXAMPLE_DIR / "output"
JOB_DIR = BASE_DIR / ".runtime" / "protein_design_jobs"
DEFAULT_TARGET = "5C3T_18-132"

TARGET_PRESETS = {
    "8TCG": {
        "chains": ["A", "B", "C"],
        "hotspots": {
            "A": [150],
            "B": [150],
        },
        "files": {
            "bindcraft": EXAMPLE_DIR / "target" / "8TCG_pruned.pdb",
            "boltzgen": EXAMPLE_DIR / "target" / "8TCG_pruned.pdb",
            "rfdiffusion": EXAMPLE_DIR / "target" / "8TCG.pdb",
            "pxdesign": EXAMPLE_DIR / "target" / "8TCG_pruned.cif",
        },
    },
    "5C3T_18-132": {
        "chains": ["A"],
        "hotspots": {},
        "files": {
            "bindcraft": EXAMPLE_DIR / "target" / "5C3T_18-132.pdb",
            "boltzgen": EXAMPLE_DIR / "target" / "5C3T_18-132.pdb",
            "rfdiffusion": EXAMPLE_DIR / "target" / "5C3T_18-132.pdb",
            "pxdesign": EXAMPLE_DIR / "target" / "5C3T_18-132.pdb",
        },
    }
}

VENVS = {
    "bindcraft": BASE_DIR / "env" / "bindcraft" / ".venv" / "bin" / "python",
    "boltzgen": BASE_DIR / "env" / "boltzgen" / ".venv" / "bin" / "python",
    "rfdiffusion": BASE_DIR / "env" / "rfd3_venv" / "bin" / "python3",
    "pxdesign": BASE_DIR / "env" / "pxdesign" / "bin" / "pxdesign",
}

def relpath(path, start=BASE_DIR):
    return os.path.relpath(os.fspath(path), os.fspath(start))

def normalize_path_arg(value):
    path = Path(value)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path.resolve()

def get_pxdesign_jax_runtime_lib_dirs():
    base = BASE_DIR / ".runtime" / "pxdesign_cudnn9" / "nvidia"
    lib_dirs = [
        base / "cudnn" / "lib",
        base / "cublas" / "lib",
        base / "cuda_nvrtc" / "lib",
        BASE_DIR / "env" / "pxdesign" / "lib" / "python3.11" / "site-packages" / "nvidia" / "cuda_runtime" / "lib",
    ]
    return [path for path in lib_dirs if path.exists()]

def get_cuda_home():
    for path in (Path("/opt/cuda-12.8"), Path("/usr/local/cuda")):
        if (path / "bin" / "ptxas").exists():
            return path
    return Path("/usr/local/cuda")

class ToolRunner:
    @staticmethod
    def write_job_record(tool_name, pid, log_file, cmd, gpu_id, output_dir=None):
        JOB_DIR.mkdir(parents=True, exist_ok=True)
        record = {
            "tool": tool_name,
            "pid": pid,
            "pgid": pid,
            "gpu": gpu_id,
            "log_file": relpath(log_file),
            "output_dir": relpath(output_dir) if output_dir else None,
            "command": cmd,
            "started_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        with open(JOB_DIR / f"{tool_name}.json", "w") as handle:
            json.dump(record, handle, indent=2)

    @staticmethod
    def run_command(cmd, tool_name, gpu_id=0, nohup=False, dry_run=False, output_dir=None):
        if dry_run:
            print(f"[DRY-RUN] Tool: {tool_name}, GPU: {gpu_id}, Command:\n{cmd}")
            return "dry_run_success"

        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
        
        if tool_name == "bindcraft":
            env["PYROSETTA_DIR"] = relpath(BASE_DIR / "env" / "bindcraft" / ".venv" / "lib" / "python3.10" / "site-packages" / "pyrosetta")
            conda_prefix = env.get("CONDA_PREFIX")
            if conda_prefix:
                env["LD_LIBRARY_PATH"] = f"{os.path.join(conda_prefix, 'lib')}:{env.get('LD_LIBRARY_PATH', '')}"
            env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
            env["JAX_PLATFORM_NAME"] = "gpu"
        elif tool_name == "pxdesign":
            px_bin_dir = relpath(VENVS["pxdesign"].parent)
            cuda_path = get_cuda_home()
            env["PATH"] = f"{px_bin_dir}:{cuda_path / 'bin'}:{env.get('PATH', '')}"
            env["CUDA_HOME"] = os.fspath(cuda_path)
            runtime_libs = ":".join(relpath(path) for path in get_pxdesign_jax_runtime_lib_dirs())
            ld_parts = [runtime_libs, os.fspath(cuda_path / "lib64"), env.get("LD_LIBRARY_PATH", "")]
            env["LD_LIBRARY_PATH"] = ":".join(part for part in ld_parts if part)
            env["TRITON_CACHE_DIR"] = "/tmp/pxdesign-triton-cache"
            env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
            xla_flags = env.get("XLA_FLAGS", "")
            cuda_flag = f"--xla_gpu_cuda_data_dir={os.fspath(cuda_path)}"
            if cuda_flag not in xla_flags:
                env["XLA_FLAGS"] = f"{cuda_flag} {xla_flags}".strip()

        log_dir = OUTPUT_DIR / tool_name
        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"cli_{timestamp}.log"

        if nohup:
            print(f"Running {tool_name} in background. Log: {relpath(log_file)}")
            with open(log_file, "w") as f:
                f.write(f"Command: {cmd}\n")
                f.flush()
                process = subprocess.Popen(
                    cmd,
                    env=env,
                    stdout=f,
                    stderr=f,
                    shell=True,
                    start_new_session=True,
                    cwd=BASE_DIR,
                )
            ToolRunner.write_job_record(tool_name, process.pid, log_file, cmd, gpu_id, output_dir=output_dir)
            print(f"Started {tool_name} pid={process.pid}")
            return f"Started {tool_name} in background"
        else:
            print(f"Running {tool_name} in foreground...")
            subprocess.run(cmd, env=env, shell=True, check=True, cwd=BASE_DIR)
            return f"Successfully ran {tool_name}"

class Utils:
    @staticmethod
    def parse_chain_list(value):
        if not value: return None
        return [item.strip() for item in value.split(",") if item.strip()]

    @staticmethod
    def parse_hotspot_string(value):
        if not value: return None
        hotspot_dict = OrderedDict()
        for item in value.split(","):
            item = item.strip()
            if not item: continue
            chain_id = item[0]
            residue_id = int(item[1:])
            hotspot_dict.setdefault(chain_id, []).append(residue_id)
        return dict(hotspot_dict)

    @staticmethod
    def format_hotspots_csv(hotspots):
        entries = []
        for chain_id, residues in hotspots.items():
            for residue_id in residues:
                entries.append(f"{chain_id}{residue_id}")
        return ",".join(entries)

    @staticmethod
    def format_boltz_binding_types(hotspots):
        binding_types = []
        for chain_id, residues in hotspots.items():
            if not residues: continue
            binding_types.append({"chain": {"id": chain_id, "binding": ",".join(str(r) for r in residues)}})
        return binding_types

    @staticmethod
    def slugify_name(value):
        return re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()

    @staticmethod
    def apply_overrides(config, overrides):
        for assignment in overrides or []:
            if "=" not in assignment: continue
            path, raw_value = assignment.split("=", 1)
            value = yaml.safe_load(raw_value)
            
            parts = [p for p in path.split(".") if p]
            node = config
            for part in parts[:-1]:
                if isinstance(node, list):
                    node = node[int(part)]
                else:
                    if part not in node or node[part] is None: node[part] = {}
                    node = node[part]
            
            last = parts[-1]
            if isinstance(node, list):
                node[int(last)] = value
            else:
                node[last] = value
        return config

    @staticmethod
    def get_pdb_chain_ranges(pdb_path, selected_chains=None):
        chain_to_residues = OrderedDict()
        with open(pdb_path, "r") as handle:
            for line in handle:
                if not line.startswith("ATOM"): continue
                chain_id = line[21].strip() or "A"
                if selected_chains and chain_id not in selected_chains: continue
                try:
                    residue_id = int(line[22:26])
                except ValueError: continue
                chain_to_residues.setdefault(chain_id, set()).add(residue_id)
        
        chain_ranges = []
        for chain_id, residues in chain_to_residues.items():
            if not residues: continue
            sorted_res = sorted(residues)
            chain_ranges.append((chain_id, sorted_res[0], sorted_res[-1]))
        return chain_ranges

class ProteinDesignCore:
    def __init__(self, dry_run=False):
        self.dry_run = dry_run

    def resolve_target_context(self, tool_name, target=DEFAULT_TARGET, target_file=None, target_chains=None, hotspots=None):
        preset = TARGET_PRESETS.get(target.upper())
        if target_file:
            resolved_file = normalize_path_arg(target_file)
        elif preset:
            resolved_file = preset["files"][tool_name]
        else:
            raise ValueError(f"No preset for target {target}. Provide target_file.")

        chains = Utils.parse_chain_list(target_chains)
        if not chains and preset:
            chains = list(preset["chains"])
        
        parsed_hotspots = Utils.parse_hotspot_string(hotspots)
        if parsed_hotspots is None and preset:
            parsed_hotspots = {c: list(r) for c, r in preset["hotspots"].items()}
        if parsed_hotspots is None:
            parsed_hotspots = {}

        return {
            "target_file": resolved_file,
            "chains": chains,
            "hotspots": parsed_hotspots,
        }

    def resolve_output_dir(self, tool_name, output_dir=None):
        if output_dir:
            return normalize_path_arg(output_dir)
        run_tag = datetime.datetime.now().strftime("run_%Y%m%d_%H%M%S")
        return OUTPUT_DIR / tool_name / run_tag

    def design_rfdiffusion(self, params):
        target = self.resolve_target_context("rfdiffusion", **params.get("target_params", {}))
        template_path = EXAMPLE_DIR / "8tcg_rfd3.json"
        with open(template_path, 'r') as f:
            config = json.load(f)

        spec_config = next(iter(config.values()))
        spec_name = f"{Utils.slugify_name(params.get('target_params', {}).get('target', DEFAULT_TARGET))}_design"
        config = {spec_name: spec_config}

        rfd_output_dir = self.resolve_output_dir("rfdiffusion", params.get("output_dir"))
        os.makedirs(rfd_output_dir, exist_ok=True)
        gen_config_path = rfd_output_dir / "rfd3_input.json"

        spec_config["input"] = os.path.relpath(target["target_file"], gen_config_path.parent)
        spec_config["contig"] = (
            f"{params.get('length', '50-70')},/0,"
            f"{','.join(f'{c}{s}-{e}' for c, s, e in Utils.get_pdb_chain_ranges(target['target_file'], target['chains']))}"
        )
        if target["hotspots"]:
            spec_config["infer_ori_strategy"] = "hotspots"
            spec_config["select_hotspots"] = {f"{c}{r}": "CA" for c, res in target["hotspots"].items() for r in res}
        
        Utils.apply_overrides(config, params.get("overrides"))
        
        if not self.dry_run:
            with open(gen_config_path, 'w') as f:
                json.dump(config, f, indent=4)

        rfd_python = VENVS["rfdiffusion"]
        rfd_entry = BASE_DIR / "env" / "rfd3_venv" / "bin" / "rfd3"
        mpnn_python = VENVS["bindcraft"]
        mpnn_script = BASE_DIR / "scripts" / "rfdiffusion_mpnn.py"
        trajectories = params.get("trajectories") or 4
        batch_size = min(trajectories, params.get("rfd_batch_size") or 2)
        n_batches = math.ceil(trajectories / batch_size)

        rfd_cmd = (
            f"{shlex.quote(relpath(rfd_python))} {shlex.quote(relpath(rfd_entry))} "
            f"out_dir={shlex.quote(relpath(rfd_output_dir))} "
            f"diffusion_batch_size={batch_size} "
            f"n_batches={n_batches} "
            f"inputs={shlex.quote(relpath(gen_config_path))}"
        )
        mpnn_cmd = (
            f"{shlex.quote(relpath(mpnn_python))} {shlex.quote(relpath(mpnn_script))} "
            f"--input_dir {shlex.quote(relpath(rfd_output_dir))} "
            f"--output_dir {shlex.quote(relpath(rfd_output_dir / 'mpnn'))} "
            f"--num_seqs {params.get('mpnn_num_seqs', 1)} "
            f"--sampling_temp {params.get('mpnn_temperature', 0.1)}"
        )
        cmd = f"{rfd_cmd} && {mpnn_cmd}"
        return ToolRunner.run_command(
            cmd,
            "rfdiffusion",
            params.get("gpu", 0),
            params.get("nohup", False),
            self.dry_run,
            output_dir=rfd_output_dir,
        )

    def design_boltzgen(self, params):
        target = self.resolve_target_context("boltzgen", **params.get("target_params", {}))
        template_path = EXAMPLE_DIR / "8tcg_boltz.yaml"
        with open(template_path, 'r') as f:
            config = yaml.safe_load(f)

        run_output_dir = self.resolve_output_dir("boltzgen", params.get("output_dir"))
        os.makedirs(run_output_dir, exist_ok=True)
        gen_config_path = run_output_dir / "boltzgen_input.yaml"

        file_entity = config["entities"][0]["file"]
        file_entity["path"] = os.path.relpath(target["target_file"], gen_config_path.parent)
        if target["chains"]:
            file_entity["include"] = [{"chain": {"id": c}} for c in target["chains"]]
        if target["hotspots"]:
            file_entity["binding_types"] = Utils.format_boltz_binding_types(target["hotspots"])

        length = params.get("length", "50-70")
        if "-" in length:
            lo, hi = length.split("-", 1)
            seq_spec = f"{int(lo)}..{int(hi)}"
        else:
            seq_spec = f"{int(length)}..{int(length)}"
        
        for entity in reversed(config.get("entities", [])):
            if entity.get("protein"):
                entity["protein"]["sequence"] = seq_spec
                break
        
        Utils.apply_overrides(config, params.get("overrides"))
        
        if not self.dry_run:
            with open(gen_config_path, 'w') as f:
                yaml.dump(config, f, sort_keys=False)

        python_bin = VENVS["boltzgen"]
        boltz_bin = python_bin.parent / "boltzgen"
        trajectories = params.get("trajectories") or 4
        cmd = (
            f"{relpath(boltz_bin)} run {relpath(gen_config_path)} "
            f"--output {relpath(run_output_dir)} "
            f"--protocol {params.get('boltz_protocol') or 'protein-anything'} "
            f"--num_designs {trajectories} --no_subprocess"
        )
        batch_size = params.get("boltz_diffusion_batch_size") or min(trajectories, 2)
        cmd += f" --diffusion_batch_size {batch_size}"
        return ToolRunner.run_command(
            cmd,
            "boltzgen",
            params.get("gpu", 0),
            params.get("nohup", False),
            self.dry_run,
            output_dir=run_output_dir,
        )

    def design_bindcraft(self, params):
        target = self.resolve_target_context("bindcraft", **params.get("target_params", {}))
        template_path = EXAMPLE_DIR / "8tcg_bindcraft.json"
        with open(template_path, 'r') as f:
            config = json.load(f)
        
        length = params.get("length", "50-70")
        if "-" in length:
            config["lengths"] = [int(x) for x in length.split("-")]
        else:
            config["lengths"] = [int(length), int(length)]
        
        config["binder_name"] = params.get("target_params", {}).get("target", DEFAULT_TARGET)
        if target["chains"]:
            config["chains"] = ",".join(target["chains"])
        config["target_hotspot_residues"] = Utils.format_hotspots_csv(target["hotspots"])
        config["number_of_final_designs"] = params.get("trajectories", 4)
        
        run_output_dir = self.resolve_output_dir("bindcraft", params.get("output_dir"))
        os.makedirs(run_output_dir, exist_ok=True)
        
        # Converted PDB if needed
        target_path = Path(target["target_file"])
        if target_path.suffix.lower() != ".pdb":
            converted_path = run_output_dir / f"{target_path.stem}.converted.pdb"
            if not self.dry_run:
                convert_cmd = [str(VENVS["bindcraft"]), "-c", 
                    f"from Bio.PDB import MMCIFParser, PDBIO; parser=MMCIFParser(QUIET=True); structure=parser.get_structure('x', {target_path.as_posix()!r}); io=PDBIO(); io.set_structure(structure); io.save({converted_path.as_posix()!r})"]
                subprocess.run(convert_cmd, check=True)
            target_path = converted_path
        
        config["starting_pdb"] = relpath(target_path)
        config["design_path"] = relpath(run_output_dir) + "/"
        Utils.apply_overrides(config, params.get("overrides"))
        
        gen_config_path = run_output_dir / "bindcraft_settings.json"
        if not self.dry_run:
            with open(gen_config_path, 'w') as f:
                json.dump(config, f, indent=4)
        
        python_bin = VENVS["bindcraft"]
        filters = normalize_path_arg(params.get("bindcraft_filters") or TOOLS_DIR / "BindCraft" / "settings_filters" / "default_filters.json")
        advanced = normalize_path_arg(params.get("bindcraft_advanced") or EXAMPLE_DIR / "8tcg_advanced_optimized.json")
        cmd = (
            f"{relpath(python_bin)} -u {relpath(TOOLS_DIR / 'BindCraft' / 'bindcraft.py')} "
            f"--settings {relpath(gen_config_path)} --filters {relpath(filters)} --advanced {relpath(advanced)}"
        )
        return ToolRunner.run_command(
            cmd,
            "bindcraft",
            params.get("gpu", 0),
            params.get("nohup", False),
            self.dry_run,
            output_dir=run_output_dir,
        )

    def design_pxdesign(self, params):
        target = self.resolve_target_context("pxdesign", **params.get("target_params", {}))
        template_path = EXAMPLE_DIR / "8tcg_pxdesign.yaml"
        with open(template_path, 'r') as f:
            config = yaml.safe_load(f)
        
        length = params.get("length", "50-70")
        config["binder_length"] = int(length.split("-")[-1])
        config["target"]["file"] = relpath(target["target_file"])
        if target["chains"]:
            chain_config = {}
            for c in target["chains"]:
                chain_config[c] = {"hotspots": target["hotspots"][c]} if c in target["hotspots"] else "all"
            config["target"]["chains"] = chain_config
        
        Utils.apply_overrides(config, params.get("overrides"))
        
        run_output_dir = self.resolve_output_dir("pxdesign", params.get("output_dir"))
        os.makedirs(run_output_dir, exist_ok=True)
        gen_config_path = run_output_dir / "pxdesign_input.yaml"
        if not self.dry_run:
            with open(gen_config_path, 'w') as f:
                yaml.dump(config, f)
        
        px_bin = VENVS["pxdesign"]
        cmd = (
            f"{relpath(px_bin)} pipeline --preset {params.get('px_preset') or 'extended'} "
            f"-i {relpath(gen_config_path)} -o {relpath(run_output_dir)} "
            f"--N_sample {params.get('trajectories') or 4} --N_step {params.get('px_n_step') or 400} "
            f"--N_max_runs {params.get('px_n_max_runs') or 1} --dtype {params.get('px_dtype') or 'bf16'}"
        )
        return ToolRunner.run_command(
            cmd,
            "pxdesign",
            params.get("gpu", 0),
            params.get("nohup", False),
            self.dry_run,
            output_dir=run_output_dir,
        )
