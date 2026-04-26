#!/usr/bin/env python3
import subprocess
import os
import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "example" / "output"

def cleanup_output():
    if OUTPUT_DIR.exists():
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = OUTPUT_DIR.parent / f"output_backup_{timestamp}"
        print(f"Moving existing output to {backup_dir} to avoid NFS locks")
        try:
            OUTPUT_DIR.rename(backup_dir)
        except Exception as e:
            print(f"Warning: rename failed ({e}), attempting rm -rf as fallback")
            subprocess.run(f"rm -rf {OUTPUT_DIR}", shell=True)
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def run():
    cleanup_output()
    
    commands = [
        # BindCraft (GPU 0)
        "python scripts/run_bindcraft.py --gpu 0 --trajectories 1 --bindcraft-num-designs 100 --bindcraft-num-seqs 100 --bindcraft-max-mpnn-sequences 100 --nohup",
        # BoltzGen (GPU 1)
        "python scripts/run_boltzgen.py --gpu 1 --trajectories 1 --boltz-inverse-fold-num-sequences 100 --nohup",
        # RFDiffusion (GPU 2)
        "python scripts/run_rfdiffusion.py --gpu 2 --trajectories 1 --mpnn-num-seqs 100 --nohup",
        # PXDesign (GPU 3)
        "python scripts/run_pxdesign.py --gpu 3 --trajectories 100 --nohup"
    ]

    for cmd in commands:
        print(f"Launching: {cmd}")
        subprocess.run(cmd, shell=True, check=True, cwd=BASE_DIR)

if __name__ == "__main__":
    run()
