#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from scripts.runners.boltzgen import BoltzGenRunner
from scripts.core.target import resolve_target_file

def main():
    parser = argparse.ArgumentParser(description="BoltzGen Design Runner (Comprehensive)")
    parser.add_argument("--target", default="5C3T_18-132", help="Target name")
    parser.add_argument("--length", default="50-70", help="Binder length")
    parser.add_argument("--trajectories", type=int, default=1, help="Number of trajectories (diffusion backbones)")
    parser.add_argument("--boltz-inverse-fold-num-sequences", type=int, default=100, help="Number of sequences per backbone")
    parser.add_argument("--gpu", type=int, default=1, help="GPU ID")
    parser.add_argument("--boltz-protocol", default="protein-anything")
    parser.add_argument("--filter-config", default=str(BASE_DIR / "scripts" / "design_filters.yaml"))
    parser.add_argument("--run-rosetta-analysis", action="store_true", default=True)
    parser.add_argument("--output-dir", help="Output directory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--nohup", action="store_true")

    args = parser.parse_args()
    args.tool = "boltzgen"
    
    args.target_file = resolve_target_file(args.target, "boltzgen")
    
    runner = BoltzGenRunner(args)
    runner.run()

if __name__ == "__main__":
    main()
