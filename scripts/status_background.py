#!/usr/bin/env python3
"""Show background protein-design job status."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
JOB_DIR = BASE_DIR / ".runtime" / "protein_design_jobs"


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def read_text(path_value: str | None) -> str:
    if not path_value:
        return ""
    path = BASE_DIR / path_value
    if not path.exists() or not path.is_file():
        return ""
    return path.read_text(errors="replace")


def infer_completed_state(record: dict) -> str:
    log_text = read_text(record.get("log_file"))
    lowered = log_text.lower()
    if "traceback (most recent call last)" in lowered or "error:" in lowered:
        return "FAILED"

    tool = record.get("tool")
    output_dir_value = record.get("output_dir")
    if not output_dir_value:
        output_dir_value = infer_output_dir_from_command(record.get("command", ""))
    output_dir = BASE_DIR / output_dir_value if output_dir_value else None
    if tool == "rfdiffusion" and output_dir and (output_dir / "mpnn" / "summary.csv").exists():
        return "SUCCEEDED"
    if tool == "boltzgen" and ("pipeline completed" in lowered or "completed successfully" in lowered):
        return "SUCCEEDED"
    if tool == "pxdesign" and "succeeded. saved to" in lowered:
        return "SUCCEEDED"
    if tool == "bindcraft" and output_dir and (output_dir / "final_design_stats.csv").exists():
        return "SUCCEEDED"
    return "EXITED"


def infer_output_dir_from_command(command: str) -> str | None:
    patterns = (
        r"out_dir=([^\s]+)",
        r"--output\s+([^\s]+)",
        r"--settings\s+([^\s]+)/bindcraft_settings\.json",
        r"-o\s+([^\s]+)",
    )
    for pattern in patterns:
        match = re.search(pattern, command)
        if match:
            return match.group(1)
    return None


def main() -> int:
    if not JOB_DIR.exists():
        print("No job records found.")
        return 0

    for record_path in sorted(JOB_DIR.glob("*.json")):
        with open(record_path) as handle:
            record = json.load(handle)
        pid = int(record["pid"])
        state = "RUNNING" if is_running(pid) else infer_completed_state(record)
        print(
            f"{record['tool']}: {state} pid={pid} gpu={record.get('gpu')} "
            f"log={record.get('log_file')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
