#!/usr/bin/env python3
"""Stop background protein-design jobs started by the unified CLI."""

from __future__ import annotations

import json
import os
import signal
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
JOB_DIR = BASE_DIR / ".runtime" / "protein_design_jobs"


def main() -> int:
    if not JOB_DIR.exists():
        print("No job records found.")
        return 0

    for record_path in sorted(JOB_DIR.glob("*.json")):
        with open(record_path) as handle:
            record = json.load(handle)
        pid = int(record["pid"])
        try:
            os.killpg(pid, signal.SIGTERM)
            print(f"Stopped {record['tool']} pid={pid}")
        except ProcessLookupError:
            print(f"{record['tool']} pid={pid} already exited")
        except PermissionError as exc:
            print(f"Could not stop {record['tool']} pid={pid}: {exc}")
        if not record_path.exists():
            continue
        record_path.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
