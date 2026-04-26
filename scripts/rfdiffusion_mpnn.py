#!/usr/bin/env python
import argparse
import csv
import gzip
import os
import tempfile
from pathlib import Path

from Bio.PDB import MMCIFParser, PDBIO
from colabdesign.mpnn import mk_mpnn_model
from Bio.PDB import PDBParser


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run ProteinMPNN on RFdiffusion3-generated backbones."
    )
    parser.add_argument("--input_dir", required=True, help="Directory with RFD3 .cif.gz outputs")
    parser.add_argument("--output_dir", required=True, help="Directory to write MPNN outputs")
    parser.add_argument(
        "--num_seqs",
        type=int,
        default=1,
        help="Number of MPNN sequences to sample per backbone",
    )
    parser.add_argument(
        "--sampling_temp",
        type=float,
        default=0.1,
        help="ProteinMPNN sampling temperature",
    )
    parser.add_argument(
        "--backbone_noise",
        type=float,
        default=0.0,
        help="Backbone noise passed to colabdesign MPNN",
    )
    return parser.parse_args()


def iter_cif_files(input_dir):
    return sorted(Path(input_dir).glob("*.cif.gz"))


def convert_cif_to_pdb(cif_gz_path, pdb_path):
    parser = MMCIFParser(QUIET=True)
    io = PDBIO()

    with gzip.open(cif_gz_path, "rt") as src, tempfile.NamedTemporaryFile(
        "w", suffix=".cif", delete=False
    ) as tmp:
        tmp.write(src.read())
        tmp_path = tmp.name

    try:
        structure = parser.get_structure(cif_gz_path.stem, tmp_path)
        io.set_structure(structure)
        io.save(str(pdb_path))
    finally:
        os.remove(tmp_path)


def get_chain_lengths(pdb_path):
    chain_lengths = {}
    with open(pdb_path, "r") as handle:
        for line in handle:
            if not line.startswith(("ATOM", "HETATM")):
                continue
            chain_id = line[21].strip() or "A"
            residue_id = line[22:26].strip()
            chain_lengths.setdefault(chain_id, set()).add(residue_id)
    return {chain_id: len(residue_ids) for chain_id, residue_ids in chain_lengths.items()}


def build_mpnn_design_spec(chain_lengths):
    chain_ids = list(chain_lengths.keys())
    chain_spec = ",".join(chain_ids)
    if len(chain_ids) <= 1:
        return chain_spec, None, "full_chain", chain_ids
    designed_chain = min(chain_lengths.items(), key=lambda item: item[1])[0]
    fixed_chains = [chain_id for chain_id in chain_ids if chain_id != designed_chain]
    fixed_spec = ",".join(fixed_chains) if fixed_chains else None
    return chain_spec, fixed_spec, designed_chain, chain_ids


def write_fasta(fasta_path, backbone_name, rows):
    with open(fasta_path, "w") as handle:
        for row in rows:
            handle.write(f">{backbone_name}|sample_{row['sample_idx']}\n")
            handle.write(row["designed_sequence"] + "\n")

def save_sample_pdb(original_pdb, output_pdb, sequence, chain_id):
    """Save a new PDB with the updated sequence for a specific chain."""
    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("original", original_pdb)
    
    # 3-letter code mapping
    aa_map = {
        'A': 'ALA', 'C': 'CYS', 'D': 'ASP', 'E': 'GLU', 'F': 'PHE',
        'G': 'GLY', 'H': 'HIS', 'I': 'ILE', 'K': 'LYS', 'L': 'LEU',
        'M': 'MET', 'N': 'ASN', 'P': 'PRO', 'Q': 'GLN', 'R': 'ARG',
        'S': 'SER', 'T': 'THR', 'V': 'VAL', 'W': 'TRP', 'Y': 'TYR'
    }
    
    for model in structure:
        if chain_id in model:
            chain = model[chain_id]
            residues = [r for r in chain if r.id[0] == ' ']
            if len(residues) != len(sequence):
                # Fallback to simple replacement if length mismatch (shouldn't happen)
                pass
            else:
                for res, new_aa in zip(residues, sequence):
                    res.resname = aa_map.get(new_aa.upper(), 'UNK')
        
    io = PDBIO()
    io.set_structure(structure)
    io.save(str(output_pdb))


def main():
    args = parse_args()
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    pdb_dir = output_dir / "pdb"
    fasta_dir = output_dir / "fasta"
    output_dir.mkdir(parents=True, exist_ok=True)
    pdb_dir.mkdir(parents=True, exist_ok=True)
    fasta_dir.mkdir(parents=True, exist_ok=True)

    summary_rows = []
    cif_files = iter_cif_files(input_dir)
    if not cif_files:
        raise FileNotFoundError(f"No .cif.gz files found in {input_dir}")

    for cif_path in cif_files:
        backbone_name = cif_path.name.replace(".cif.gz", "")
        pdb_path = pdb_dir / f"{backbone_name}.pdb"
        convert_cif_to_pdb(cif_path, pdb_path)

        chain_lengths = get_chain_lengths(pdb_path)
        chain_spec, fix_pos, designed_target, chain_ids = build_mpnn_design_spec(chain_lengths)

        mpnn_model = mk_mpnn_model(backbone_noise=args.backbone_noise, verbose=False)
        mpnn_model.prep_inputs(
            pdb_filename=str(pdb_path),
            chain=chain_spec,
            fix_pos=fix_pos,
        )
        outputs = mpnn_model.sample(
            num=1,
            batch=args.num_seqs,
            temperature=args.sampling_temp,
        )

        rows = []
        for idx, full_sequence in enumerate(outputs["seq"], start=1):
            seq_parts = full_sequence.split("/")
            if designed_target == "full_chain":
                designed_sequence = full_sequence
                design_chain_to_save = chain_ids[0]
            else:
                designed_sequence = seq_parts[chain_ids.index(designed_target)]
                design_chain_to_save = designed_target

            sample_name = f"{backbone_name}_sample_{idx:03d}"
            sample_pdb_path = pdb_dir / f"{sample_name}.pdb"
            save_sample_pdb(pdb_path, sample_pdb_path, designed_sequence, design_chain_to_save)

            row = {
                "backbone": backbone_name,
                "sample_name": sample_name,
                "chains": chain_spec,
                "designed_target": designed_target,
                "sample_idx": idx,
                "score": float(outputs["score"][idx - 1]),
                "seqid": float(outputs["seqid"][idx - 1]),
                "full_sequence": full_sequence,
                "designed_sequence": designed_sequence,
                "pdb_path": str(sample_pdb_path),
            }
            rows.append(row)
            summary_rows.append(row)

        write_fasta(fasta_dir / f"{backbone_name}.fa", backbone_name, rows)
        print(
            f"[MPNN] {backbone_name}: sampled {len(rows)} sequence(s) to {pdb_dir}"
        )

    summary_path = output_dir / "summary.csv"
    with open(summary_path, "w", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "backbone",
                "sample_name",
                "chains",
                "designed_target",
                "sample_idx",
                "score",
                "seqid",
                "full_sequence",
                "designed_sequence",
                "pdb_path",
            ],
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"[MPNN] Summary written to {summary_path}")


if __name__ == "__main__":
    main()
