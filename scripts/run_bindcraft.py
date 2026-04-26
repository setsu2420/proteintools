#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from scripts.runners.bindcraft import BindCraftRunner
from scripts.core.target import resolve_target_file

def main():
    parser = argparse.ArgumentParser(description="BindCraft Design Runner (Comprehensive)")
    parser.add_argument("--target", default="5C3T_18-132", help="Target name")
    parser.add_argument("--length", default="50-70", help="Binder length")
    parser.add_argument("--trajectories", type=int, default=1, help="Max hallucination trajectories")
    parser.add_argument("--bindcraft-num-designs", type=int, default=100, help="Total target number of accepted designs")
    parser.add_argument("--bindcraft-num-seqs", type=int, default=100, help="Number of MPNN sequences per trajectory")
    parser.add_argument("--bindcraft-max-mpnn-sequences", type=int, default=100, help="Stop after this many accepted MPNN designs per trajectory")
    parser.add_argument("--gpu", type=int, default=0, help="GPU ID")
    parser.add_argument("--bindcraft-filters", help="Path to filters.json")
    parser.add_argument("--bindcraft-advanced", help="Path to advanced_settings.json template")
    parser.add_argument("--filter-config", default=str(BASE_DIR / "scripts" / "design_filters.yaml"), help="Rosetta filtering config")
    parser.add_argument("--run-rosetta-analysis", action="store_true", default=True)
    parser.add_argument("--output-dir", help="Output directory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--nohup", action="store_true")

    args = parser.parse_args()
    args.tool = "bindcraft"
    
    args.target_file = resolve_target_file(args.target, "bindcraft")
    
    runner = BindCraftRunner(args)
    runner.run()

if __name__ == "__main__":
    main()
