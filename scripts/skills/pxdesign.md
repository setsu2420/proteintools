---
name: pxdesign
description: Skill for protein binder design using the PXDesign JAX-based pipeline.
---
# PXDesign Skill

PXDesign is a protein design pipeline that uses JAX-based optimization and the Protenix model for high-fidelity binder design.

## Capabilities
- **JAX-Accelerated**: High-performance optimization using XLA.
- **Protenix-Based**: Leverages advanced protein structure prediction models.
- **Extended Pipeline**: Supports multi-step refinement and sampling.

## Workflow
1. **Target Preparation**: Define target chains and hotspots.
2. **Algorithm Selection**: Set diffusion steps and sample counts.
3. **Execution**: Call the `pxdesign` tool to run the extended pipeline.

## Tool Mapping
The `pxdesign` tool in the agent's arsenal is the primary interface. It accepts:
- `target_params`: Target identifier and hotspots.
- `trajectories`: Number of samples.
- `px_preset`: Pipeline preset (e.g., 'extended').
- `px_n_step`: Number of diffusion steps.

## Example Usage
"Run the PXDesign extended pipeline to generate 4 binders for target 8TCG with 400 steps."
