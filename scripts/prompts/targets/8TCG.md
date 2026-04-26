# Target-Specific Prompt: 8TCG

Target 8TCG is a complex protein assembly. When designing binders for 8TCG, pay attention to the following:

## Structural Characteristics
- **Chains**: A, B, C.
- **Hotspots**: A150 and B150 are critical interface residues.

## Design Strategy
- **BindCraft**: Use high trajectories (at least 20) for better diversity.
- **BoltzGen**: Ensure the protocol is set to 'protein-anything'.
- **Length**: Binders for this target are typically between 50 and 80 residues.

## Constraints
- Avoid hydrophobic patches on the binder surface.
- Ensure pLDDT > 80 and pAE_interaction < 10 for validated designs.
