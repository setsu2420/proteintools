# Project Layout

This repository is organized around a single production entrypoint:

- `protein_design.py`
  Unified CLI for `bindcraft`, `boltzgen`, `rfdiffusion`, and `pxdesign`

## Top-level directories

- `docs/`
  Project-facing operational documentation
- `env/`
  Tool-specific virtual environments
- `example/`
  Maintained presets, target structures, and current run outputs
- `scripts/`
  Small helper scripts that are still used by the production CLI
- `tools/`
  Vendored upstream tool code

## example/

- `example/target/`
  Maintained target structures
- `example/8tcg_*.json|yaml`
  Maintained baseline presets for the unified CLI
- `example/output/`
  Runtime outputs only

## scripts/

- `scripts/rfdiffusion_mpnn.py`
  Production post-processing step for RFdiffusion3 outputs

No ad-hoc run scripts should be added here; all execution goes through `protein_design.py`.

## tools/

- `tools/BindCraft/`
- `tools/boltzgen/`
- `tools/PXDesign/`

These directories are treated as upstream/vendor code. Local project logic should stay in:

- `protein_design.py`
- `scripts/`
- `docs/`

## Output policy

- Keep only current, meaningful run outputs in `example/output/`
- Do not commit auto-generated temporary configs outside run directories
- Prefer per-run directories like `example/output/<tool>/run_YYYYMMDD_HHMMSS/`

## Path policy

- Project-owned configs and CLI-generated files should use repository-relative paths
- Avoid hard-coded absolute paths in maintained templates and docs
- Third-party tools may still emit absolute paths in their own logs
