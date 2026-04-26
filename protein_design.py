#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent))

from scripts.core.target import TARGET_PRESETS, resolve_target_file
from scripts.core.utils import BASE_DIR, EXAMPLE_DIR, OUTPUT_DIR, normalize_path_arg
from scripts.runners.bindcraft import BindCraftRunner
from scripts.runners.boltzgen import BoltzGenRunner
from scripts.runners.rfdiffusion import RFDiffusionRunner
from scripts.runners.pxdesign import PXDesignRunner

def main():
    parser = argparse.ArgumentParser(description="Unified Protein Design CLI (Modular V2)")
    parser.add_argument("--list-targets", action="store_true", help="List built-in target presets and exit")
    parser.add_argument("--tool", choices=["bindcraft", "boltzgen", "rfdiffusion", "pxdesign"])
    parser.add_argument("--target", default="5C3T_18-132", help="Target name")
    parser.add_argument("--length", default="50-70", help="Binder length")
    parser.add_argument("--trajectories", type=int, default=4, help="Number of trajectories")
    parser.add_argument("--gpu", type=int, default=0, help="GPU ID")
    parser.add_argument("--target-file", help="Override the default target structure file")
    
    # Tool-specific arguments (mapped to existing runners)
    parser.add_argument("--bindcraft-filters", default=str(BASE_DIR / "scripts" / "no_filters.json"), help="BindCraft filter settings JSON")
    parser.add_argument("--bindcraft-advanced", default=str(EXAMPLE_DIR / "8tcg_advanced_optimized.json"), help="BindCraft advanced settings JSON")
    parser.add_argument("--boltz-protocol", default="protein-anything")
    parser.add_argument("--px-preset", default="extended")
    parser.add_argument("--px-n-step", type=int, default=400)
    parser.add_argument("--px-n-max-runs", type=int, default=1)
    parser.add_argument("--px-dtype", default="bf16")
    parser.add_argument("--rfd-batch-size", type=int, default=2)
    parser.add_argument("--mpnn-num-seqs", type=int, default=1)
    parser.add_argument("--mpnn-temperature", type=float, default=0.1, dest="mpnn_temperature")
    
    parser.add_argument("--output-dir", help="Explicit run output directory")
    parser.add_argument("--run-rosetta-analysis", action="store_true", default=True, help="Run Rosetta analysis (default: True)")
    parser.add_argument("--no-rosetta-analysis", action="store_false", dest="run_rosetta_analysis")
    parser.add_argument("--filter-config", default=str(BASE_DIR / "scripts" / "design_filters.yaml"), help="Path to filtering YAML")
    parser.add_argument("--nohup", action="store_true", help="Run in background")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode")

    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)
        
    args = parser.parse_args()

    if args.list_targets:
        for target_name in sorted(TARGET_PRESETS):
            print(target_name)
        return

    if not args.tool:
        parser.error("--tool is required")

    # Resolve target file
    args.target_file = resolve_target_file(args.target, args.tool, args.target_file)
    
    # Standardize path arguments
    if args.filter_config:
        args.filter_config = normalize_path_arg(args.filter_config)
    if args.bindcraft_filters:
        args.bindcraft_filters = normalize_path_arg(args.bindcraft_filters)
    if args.bindcraft_advanced:
        args.bindcraft_advanced = normalize_path_arg(args.bindcraft_advanced)

    # Dispatch to appropriate runner
    runners = {
        "bindcraft": BindCraftRunner,
        "boltzgen": BoltzGenRunner,
        "rfdiffusion": RFDiffusionRunner,
        "pxdesign": PXDesignRunner
    }
    
    runner_cls = runners[args.tool]
    runner = runner_cls(args)
    runner.run()

if __name__ == "__main__":
    main()
