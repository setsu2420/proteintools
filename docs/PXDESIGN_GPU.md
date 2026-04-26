# PXDesign GPU Notes

## Symptom

PXDesign can finish its main diffusion stage but later AF2/JAX subprocesses may log:

- `Unable to load cuDNN`
- `CUDA backend failed to initialize`

This causes the AF2/JAX part of the pipeline to fall back instead of using GPU correctly.

## Root cause

In this project environment:

- `jaxlib` is built against cuDNN 9.1.x
- the original `env/pxdesign` Python environment ships `nvidia-cudnn-cu12==8.9.2.26`

That version mismatch prevents JAX from initializing CUDA.

## Project fix

This repository now keeps an isolated runtime copy of cuDNN 9 in:

- `.runtime/pxdesign_cudnn9/`

At runtime, `protein_design.py` prepends these library directories to `LD_LIBRARY_PATH` for `pxdesign`:

- `.runtime/pxdesign_cudnn9/nvidia/cudnn/lib`
- `.runtime/pxdesign_cudnn9/nvidia/cublas/lib`
- `.runtime/pxdesign_cudnn9/nvidia/cuda_nvrtc/lib`
- `env/pxdesign/lib/python3.11/site-packages/nvidia/cuda_runtime/lib`

This avoids replacing the original torch-oriented cuDNN 8 package inside `env/pxdesign`.

## Validation

The JAX runtime check used during debugging was:

```bash
LD_LIBRARY_PATH=".runtime/pxdesign_cudnn9/nvidia/cudnn/lib:.runtime/pxdesign_cudnn9/nvidia/cublas/lib:.runtime/pxdesign_cudnn9/nvidia/cuda_nvrtc/lib:env/pxdesign/lib/python3.11/site-packages/nvidia/cuda_runtime/lib:$LD_LIBRARY_PATH" \
env/pxdesign/bin/python - <<'PY'
import jax
print(jax.devices())
PY
```

Expected result:

```text
[cuda(id=0), cuda(id=1), ...]
```

## Operational note

If PXDesign logs still show old cuDNN initialization failures, make sure you are launching it through:

```bash
python protein_design.py --tool pxdesign ...
```

and not by bypassing the unified CLI.
