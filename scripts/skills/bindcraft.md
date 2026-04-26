---
name: bindcraft
description: Skill for automated end-to-end protein binder design using BindCraft.
---
# BindCraft Skill

BindCraft is a pipeline for de novo protein binder design that leverages AlphaFold2-Multimer (AF2M) to simultaneously generate the structure of a protein binder and its interface with a specific target.

## Capabilities
- **End-to-End Design**: Jointly optimizes backbone and sequence using AF2M hallucination.
- **High-Affinity Binders**: Specifically optimized for generating binders with high experimental success rates.
- **Built-in Validation**: Uses AF2M metrics (pAE, pLDDT) to filter and rank designs.

## Workflow
1. **Target Setup**: Load target structure (PDB format) and identify chains.
2. **Hotspot Definition**: Specify important interface residues (optional but recommended).
3. **Execution**: Call the `bindcraft` tool. The pipeline handles diffusion, sequence optimization, and folding validation.

## Tool Mapping
The `bindcraft` tool in the agent's arsenal is the primary interface. It accepts:
- `target_params`: Target identifier, pdb file, and hotspots.
- `length`: Binder length range.
- `trajectories`: Number of final designs.
- `bindcraft_filters`: Custom filtering criteria.

## Example Usage
"Design a high-affinity binder for target 5C3T using BindCraft focusing on hotspots A120 and A125."
