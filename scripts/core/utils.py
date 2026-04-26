import os
import re
import datetime
import subprocess
import json
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
TOOLS_DIR = BASE_DIR / "tools"
EXAMPLE_DIR = BASE_DIR / "example"
OUTPUT_DIR = EXAMPLE_DIR / "output"
JOB_DIR = BASE_DIR / ".runtime" / "protein_design_jobs"

VENVS = {
    "bindcraft": Path("env/bindcraft/.venv/bin/python"),
    "boltzgen": Path("env/boltzgen/.venv/bin/python"),
    "rfdiffusion": Path("env/rfd3_venv/bin/python3"),
    "pxdesign": Path("env/pxdesign/bin/pxdesign"),
}

def relpath(path, start=BASE_DIR):
    return os.path.relpath(os.fspath(path), os.fspath(start))

def normalize_path_arg(value):
    if value is None: return None
    path = Path(value)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path.resolve()

def get_venv_path(tool_name):
    return BASE_DIR / VENVS[tool_name]

def slugify_name(value):
    return re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()

def get_cuda_home():
    for path in (Path("/opt/cuda-12.8"), Path("/usr/local/cuda")):
        if (path / "bin" / "ptxas").exists():
            return path
    return Path("/usr/local/cuda")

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

def run_shell_command(cmd, env, tool_name, gpu_id, nohup=False, output_dir=None):
    full_cmd = f"export CUDA_VISIBLE_DEVICES={gpu_id} && {cmd}"
    log_dir = OUTPUT_DIR / tool_name
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"cli_{timestamp}.log"

    if nohup:
        with open(log_file, "w") as handle:
            handle.write(f"Command: {full_cmd}\n")
            handle.flush()
            process = subprocess.Popen(
                full_cmd,
                env=env,
                stdout=handle,
                stderr=handle,
                shell=True,
                start_new_session=True,
                cwd=BASE_DIR,
            )
        write_job_record(tool_name, process.pid, log_file, cmd, gpu_id, output_dir=output_dir)
        return process.pid
    else:
        subprocess.run(full_cmd, env=env, shell=True, check=True, cwd=BASE_DIR)
        return True
