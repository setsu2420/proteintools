#!/usr/bin/env python3
"""Validate local files needed to run the example workflows."""

from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
REQUIRED_PATHS = (
    "protein_design.py",
    "example/target/5C3T_18-132.pdb",
    "example/8tcg_bindcraft.json",
    "example/8tcg_boltz.yaml",
    "example/8tcg_rfd3.json",
    "example/8tcg_pxdesign.yaml",
    "scripts/__init__.py",
    "scripts/agent/core.py",
    "scripts/agent/main.py",
    "scripts/rfdiffusion_mpnn.py",
    "env/bindcraft/.venv/bin/python",
    "env/boltzgen/.venv/bin/boltzgen",
    "env/rfd3_venv/bin/rfd3",
    "env/pxdesign/bin/pxdesign",
    "tools/BindCraft/bindcraft.py",
)


def main() -> int:
    missing = []
    for rel_path in REQUIRED_PATHS:
        path = BASE_DIR / rel_path
        if not path.exists():
            missing.append(rel_path)
            print(f"MISSING {rel_path}")
        else:
            marker = "EXEC" if os.access(path, os.X_OK) else "OK"
            print(f"{marker} {rel_path}")

    if missing:
        print(f"Validation failed: {len(missing)} missing path(s).")
        return 1
    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
