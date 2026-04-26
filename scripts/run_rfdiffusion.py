#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from scripts.runners.rfdiffusion import RFDiffusionRunner
from scripts.core.target import resolve_target_file

def main():
    parser = argparse.ArgumentParser(description="RFDiffusion Design Runner (Comprehensive)")
    parser.add_argument("--target", default="5C3T_18-132", help="Target name (builtin or path)")
    parser.add_argument("--length", default="50-70", help="Binder length distribution")
    parser.add_argument("--trajectories", type=int, default=1, help="Number of diffusion trajectories (backbones)")
    parser.add_argument("--mpnn-num-seqs", type=int, default=100, help="Number of MPNN sequences per backbone")
    parser.add_argument("--sampling-temp", type=float, default=0.1, dest="mpnn_temperature", help="MPNN sampling temperature")
    parser.add_argument("--gpu", type=int, default=0, help="GPU ID")
    parser.add_argument("--rfd-batch-size", type=int, default=1, help="RFDiffusion batch size")
    parser.add_argument("--filter-config", default=str(BASE_DIR / "scripts" / "design_filters.yaml"), help="Rosetta filtering config")
    parser.add_argument("--run-rosetta-analysis", action="store_true", default=True)
    parser.add_argument("--output-dir", help="Output directory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--nohup", action="store_true")

    args = parser.parse_args()
    args.tool = "rfdiffusion"
    
    args.target_file = resolve_target_file(args.target, "rfdiffusion")
    
    runner = RFDiffusionRunner(args)
    runner.run()

if __name__ == "__main__":
    main()
