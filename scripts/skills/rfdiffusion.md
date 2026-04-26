---
name: rfdiffusion
description: Skill for backbone generation using RFDiffusion and sequence design using ProteinMPNN.
---
# RFDiffusion Skill

This skill uses RFDiffusion for de novo protein backbone generation and ProteinMPNN for sequence design. It is a powerful modular workflow for general protein design tasks.

## Capabilities
- **Backbone Hallucination**: Generates diverse and physically plausible protein backbones.
- **Context-Aware Design**: Can build binders around a fixed target structure.
- **MPNN Sequence Design**: Efficiently designs amino acid sequences for any backbone.

## Workflow
1. **Contig Generation**: Define the protein segments (target chains + binder length).
2. **Diffusion Sampling**: Run RFDiffusion to generate backbones.
3. **Sequence Design**: Run ProteinMPNN on the generated backbones to find stable sequences.

## Tool Mapping
The `rfdiffusion` tool in the agent's arsenal handles both RFDiffusion and the subsequent MPNN steps. It accepts:
- `target_params`: Target identifier and chains.
- `length`: Binder length.
- `trajectories`: Number of backbones to generate.
- `mpnn_num_seqs`: Number of sequences per backbone.

## Example Usage
"Use RFDiffusion to generate 10 backbones for target 8TCG and design 2 sequences for each using MPNN."
