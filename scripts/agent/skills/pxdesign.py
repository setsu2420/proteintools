from typing import Optional
from pydantic import Field, BaseModel
from langchain.tools import BaseTool
from ..core import ProteinDesignCore
from .base import BaseToolInput, process_kwargs

class PXDesignInput(BaseToolInput):
    px_preset: str = Field(default="extended", description="PXDesign pipeline preset")
    px_dtype: str = Field(default="bf16", description="PXDesign inference dtype (fp32 or bf16)")
    px_n_step: int = Field(default=400, description="PXDesign diffusion steps")
    px_n_max_runs: int = Field(default=1, description="PXDesign max design runs")

class PXDesignTool(BaseTool):
    name: str = "pxdesign"
    description: str = "Generate binders using PXDesign pipeline. Uses JAX-based optimization."
    args_schema: type[BaseModel] = PXDesignInput
    core: ProteinDesignCore = Field(exclude=True)

    def _run(self, **kwargs) -> str:
        return self.core.design_pxdesign(process_kwargs(kwargs))
