#!/usr/bin/env python3
import argparse
import json
import os
import sys
import subprocess
import pandas as pd
import yaml
from pathlib import Path
from collections import OrderedDict

# Try to import pyrosetta
try:
    import pyrosetta as pr
    from pyrosetta.rosetta.protocols.analysis import InterfaceAnalyzerMover
    from pyrosetta.rosetta.core.select.residue_selector import ChainSelector, LayerSelector
    from pyrosetta.rosetta.protocols.rosetta_scripts import XmlObjects
    from pyrosetta.rosetta.core.simple_metrics.metrics import TotalEnergyMetric, SasaMetric
except ImportError:
    print("Error: PyRosetta not found in current environment.")
    sys.exit(1)

DALLPHABALL_READY = False

def get_dalphaball_path():
    # Attempt to find DAlphaBall in the tools directory
    return Path(__file__).resolve().parents[1] / "tools" / "BindCraft" / "functions" / "DAlphaBall.gcc"

def dalphaball_is_ready(path):
    if not path.exists():
        return False
    try:
        result = subprocess.run(["ldd", os.fspath(path)], capture_output=True, text=True, check=False)
        return "not found" not in result.stdout
    except Exception:
        return False

def init_rosetta():
    global DALLPHABALL_READY
    dalphaball = get_dalphaball_path()
    DALLPHABALL_READY = dalphaball_is_ready(dalphaball)
    opts = "-mute all -ignore_unrecognized_res true"
    if DALLPHABALL_READY:
        opts += f" -holes:dalphaball {dalphaball}"
    else:
        print("Warning: DAlphaBall is unavailable; skipping packstat and buried-unsat metrics.", flush=True)
    pr.init(opts)

def get_plddt_from_pdb(pdb_file, chains=None):
    """Extract average pLDDT (B-factors) for the specified chains."""
    plddts = {}
    current_chain = None
    chain_plddt = []
    
    with open(pdb_file, 'r') as f:
        for line in f:
            if line.startswith("ATOM"):
                chain_id = line[21].strip() or "A"
                if chains and chain_id not in chains:
                    continue
                try:
                    b_factor = float(line[60:66])
                    if chain_id != current_chain:
                        if current_chain is not None:
                            plddts[current_chain] = sum(chain_plddt) / len(chain_plddt)
                        current_chain = chain_id
                        chain_plddt = [b_factor]
                    else:
                        chain_plddt.append(b_factor)
                except ValueError:
                    continue
        if current_chain is not None and chain_plddt:
            plddts[current_chain] = sum(chain_plddt) / len(chain_plddt)
            
    return plddts

def score_interface(pdb_file, target_chains="A", binder_chain="B"):
    """Comprehensive interface scoring using Rosetta."""
    if not os.path.exists(pdb_file):
        raise FileNotFoundError(f"PDB file not found: {pdb_file}")
        
    pose = pr.pose_from_pdb(pdb_file)
    target_chains_list = [c.strip() for c in target_chains.split(",")]
    
    # InterfaceAnalyzerMover
    iam = InterfaceAnalyzerMover()
    # Convention: target_binder (e.g., "A_B" or "ABC_D")
    target_str = "".join(target_chains_list)
    iam.set_interface(f"{target_str}_{binder_chain}")
    
    scorefxn = pr.get_fa_scorefxn()
    iam.set_scorefunction(scorefxn)
    iam.set_compute_packstat(DALLPHABALL_READY)
    iam.set_compute_interface_energy(True)
    iam.set_calc_dSASA(True)
    iam.set_calc_hbond_sasaE(True)
    iam.set_compute_interface_sc(True)
    iam.set_pack_separated(True)
    
    try:
        iam.apply(pose)
    except Exception as e:
        return {"error": f"Rosetta error: {str(e)}"}

    data = iam.get_all_data()
    
    # Metrics
    interface_sc = data.sc_value if hasattr(data, 'sc_value') else None
    interface_hbonds = data.interface_hbonds if hasattr(data, 'interface_hbonds') else None
    interface_dG = iam.get_interface_dG()
    interface_dSASA = iam.get_interface_delta_sasa()
    interface_packstat = iam.get_interface_packstat() if DALLPHABALL_READY else None
    interface_dG_SASA_ratio = data.dG_dSASA_ratio * 100 if hasattr(data, 'dG_dSASA_ratio') else None
    
    # Buried Unsat
    delta_unsat = None
    if DALLPHABALL_READY:
        try:
            buns_filter = XmlObjects.static_get_filter('<BuriedUnsatHbonds report_all_heavy_atom_unsats="true" scorefxn="scorefxn" ignore_surface_res="false" use_ddG_style="true" dalphaball_sasa="1" probe_radius="1.1" burial_cutoff_apo="0.2" confidence="0" />')
            delta_unsat = buns_filter.report_sm(pose)
        except Exception:
            pass

    # Binder Total Energy
    chain_design = ChainSelector(binder_chain)
    tem = TotalEnergyMetric()
    tem.set_scorefunction(scorefxn)
    tem.set_residue_selector(chain_design)
    binder_score = tem.calculate(pose)

    # Binder SASA and interface fraction
    bsasa = SasaMetric()
    bsasa.set_residue_selector(chain_design)
    binder_sasa = bsasa.calculate(pose)
    interface_fraction = (interface_dSASA / binder_sasa) * 100 if binder_sasa > 0 else 0

    # Surface Hydrophobicity of Binder
    # We split by chain to get only the binder's pose for hydrophobicity calculation
    # This is a bit simplified compared to BindCraft's exact logic but captures the essence
    # Using LayerSelector for surface residues
    layer_sel = LayerSelector()
    layer_sel.set_layers(pick_core=False, pick_boundary=False, pick_surface=True)
    
    # Restrict layer selector to binder chain
    binder_residues = chain_design.apply(pose)
    surface_residues = layer_sel.apply(pose)
    
    hydrophobic_aa = set(['ALA', 'CYS', 'PHE', 'ILE', 'LEU', 'MET', 'PRO', 'VAL', 'TRP', 'TYR'])
    surf_count = 0
    surf_hydro_count = 0
    
    for i in range(1, pose.total_residue() + 1):
        if binder_residues[i] and surface_residues[i]:
            surf_count += 1
            if pose.residue(i).name3() in hydrophobic_aa:
                surf_hydro_count += 1
    
    surface_hydrophobicity = (surf_hydro_count / surf_count) if surf_count > 0 else 0

    # Extract pLDDTs
    plddts = get_plddt_from_pdb(pdb_file, chains=target_chains_list + [binder_chain])
    binder_plddt = plddts.get(binder_chain, 0)
    target_plddt = sum(plddts.get(c, 0) for c in target_chains_list) / len(target_chains_list) if target_chains_list else 0

    results = {
        "pdb": os.path.basename(pdb_file),
        "binder_plddt": round(binder_plddt, 2),
        "target_plddt": round(target_plddt, 2),
        "ddG": round(interface_dG, 2),
        "dSASA": round(interface_dSASA, 2),
        "shape_complementarity": round(interface_sc, 2) if interface_sc is not None else None,
        "packstat": round(interface_packstat, 2) if interface_packstat is not None else None,
        "dG_SASA_ratio": round(interface_dG_SASA_ratio, 2) if interface_dG_SASA_ratio is not None else None,
        "hbonds": interface_hbonds,
        "delta_unsat": round(delta_unsat, 2) if delta_unsat is not None else None,
        "binder_score": round(binder_score, 2),
        "surface_hydrophobicity": round(surface_hydrophobicity, 2),
        "interface_fraction": round(interface_fraction, 2)
    }
    
    return results

def apply_filters(results, filter_config):
    """Check if the design results pass the specified filters."""
    if not filter_config:
        return True, []
    
    failed_reasons = []
    for metric, config in filter_config.items():
        if metric not in results or results[metric] is None:
            continue
        
        threshold = config.get("threshold")
        if threshold is None:
            continue
            
        value = results[metric]
        higher = config.get("higher", True)
        
        if higher:
            if value < threshold:
                failed_reasons.append(f"{metric}: {value} < {threshold}")
        else:
            if value > threshold:
                failed_reasons.append(f"{metric}: {value} > {threshold}")
                
    return len(failed_reasons) == 0, failed_reasons

def main():
    parser = argparse.ArgumentParser(description="Evaluate protein binder interfaces and apply filters")
    parser.add_argument("--pdb", help="Path to a single PDB file")
    parser.add_argument("--dir", help="Directory containing PDB files")
    parser.add_argument("--target-chains", default="A", help="Target chain(s), e.g. A or A,B")
    parser.add_argument("--binder-chain", default="B", help="Binder chain, e.g. B")
    parser.add_argument("--filter-config", help="Path to a YAML file containing filter thresholds")
    parser.add_argument("--output", help="Output JSON/CSV file")
    
    args = parser.parse_args()
    
    if not args.pdb and not args.dir:
        parser.error("Either --pdb or --dir must be provided")
        
    filter_config = {}
    if args.filter_config and os.path.exists(args.filter_config):
        with open(args.filter_config, 'r') as f:
            filter_config = yaml.safe_load(f)
            
    init_rosetta()
    
    pdb_files = []
    if args.pdb:
        pdb_files.append(args.pdb)
    if args.dir:
        path = Path(args.dir)
        pdb_files.extend([str(f) for f in path.glob("**/*.pdb")])
        pdb_files.extend([str(f) for f in path.glob("**/*.cif")])
        
    all_results = []
    passed_results = []
    
    for f in pdb_files:
        print(f"Analyzing {os.path.basename(f)}...", flush=True)
        try:
            res = score_interface(f, args.target_chains, args.binder_chain)
            if "error" in res:
                print(f"  Error: {res['error']}", flush=True)
                continue
                
            passed, reasons = apply_filters(res, filter_config)
            res["passed"] = passed
            res["failed_reasons"] = ", ".join(reasons)
            
            all_results.append(res)
            if passed:
                passed_results.append(res)
                print(f"  Passed! (ddG={res['ddG']}, SC={res['shape_complementarity']})", flush=True)
            else:
                print(f"  Failed: {res['failed_reasons']}", flush=True)
                
        except Exception as e:
            print(f"Failed to analyze {f}: {e}", flush=True)
            
    if args.output:
        if args.output.endswith(".csv"):
            df = pd.DataFrame(all_results)
            df.to_csv(args.output, index=False)
        else:
            with open(args.output, "w") as out:
                json.dump(all_results, out, indent=2)
        print(f"Results saved to {args.output}", flush=True)
    else:
        print(json.dumps(all_results, indent=2), flush=True)

    print(f"\nFinal Summary: {len(passed_results)}/{len(all_results)} designs passed the filters.", flush=True)

if __name__ == "__main__":
    main()
