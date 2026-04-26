---
name: boltzgen
description: Skill for biomolecular binder design using BoltzGen.
---
# BoltzGen Skill

BoltzGen is an all-atom diffusion model that unifies protein design and structure prediction. This skill enables the agent to design binders for protein targets, small molecules, and peptides.

## Capabilities
- **De Novo Binder Design**: Generate novel protein sequences and structures that bind to a target.
- **Joint Optimization**: Simultaneously optimizes sequence and structure.
- **Protocol Support**: Supports various protocols like `protein-anything` and `nanobody-anything`.

## Workflow
1. **Target Identification**: Identify the PDBId or path to the target structure.
2. **Parameter Selection**: Define binder length (e.g., 50-70) and number of trajectories.
3. **Execution**: Call the `boltzgen` tool with the resolved parameters.

## Tool Mapping
The `boltzgen` tool in the agent's arsenal is the primary interface for this skill. It accepts:
- `target_params`: Target identifier and chains.
- `length`: Desired binder length.
- `trajectories`: Number of designs.
- `boltz_protocol`: Specific design protocol.

## Example Usage
"Generate 5 binders for target 8TCG using BoltzGen with a length of 60 residues."
