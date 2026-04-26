# Repository Guidelines

## Project Structure & Module Organization

This repository provides a unified CLI and agent wrappers for protein design tools.

- `protein_design.py` is the main command-line entry point for BindCraft, BoltzGen, RFdiffusion, and PXDesign.
- `scripts/` contains helper utilities, background job controls, analysis scripts, and agent integration code.
- `scripts/agent/` contains LangChain-style tool wrappers and shared orchestration logic.
- `example/` stores sample target structures, tool input templates, and generated outputs under `example/output/`.
- `tools/` contains vendored or checked-out upstream tool code and model assets.
- `env/` contains per-tool environment metadata and setup scripts.
- `docs/` contains operational notes and project documentation.

Generated caches and run outputs, such as `msa_cache/`, `.runtime/`, and `example/output/`, should not be treated as source code.

## Build, Test, and Development Commands

- `python protein_design.py --list-targets` lists built-in target presets.
- `python protein_design.py --tool pxdesign --target 5C3T_18-132 --trajectories 1 --dry-run` validates generated config and command without running GPU work.
- `python scripts/run_all_background.py --target 5C3T_18-132 --trajectories 1` starts all four tools independently in the background.
- `python scripts/status_background.py` checks recorded background job status.
- `python -m py_compile protein_design.py scripts/agent/core.py scripts/analyze_binder.py` syntax-checks edited Python files.

Per-tool environments live under `env/<tool>/`; use the matching interpreter or executable when testing tool-specific behavior.

## Coding Style & Naming Conventions

Use Python 3 style with 4-space indentation. Keep changes small. Prefer `pathlib.Path` for paths, `shlex.quote` for shell arguments, and explicit environment setup near runner code. Use snake_case for functions and variables, and lowercase hyphenated CLI flags, for example `--run-rosetta-analysis`.

## Testing Guidelines

There is no central test suite yet. For changes to CLI generation, run dry-run commands for the affected tools. For runtime or environment changes, run the smallest practical smoke test, preferably with `--trajectories 1`. Do not rely on cross-tool comparison as a success criterion; each tool should produce its own output directory.

## Commit & Pull Request Guidelines

The repository currently has no commit history to infer conventions from. Use concise imperative commit messages, for example `Fix PXDesign CUDA ptxas setup`. Pull requests should include the affected tool, commands run, output paths or logs checked, and any known environment assumptions such as CUDA path, GPU ID, or required model weights.

## Security & Configuration Tips

Avoid committing generated outputs, caches, credentials, or downloaded private model artifacts. Keep tool-specific secrets such as Hugging Face tokens in the environment, not in tracked files.
