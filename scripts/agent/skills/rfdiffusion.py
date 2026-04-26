from typing import Optional
from pydantic import Field, BaseModel
from langchain.tools import BaseTool
from ..core import ProteinDesignCore
from .base import BaseToolInput, process_kwargs

class RFDiffusionInput(BaseToolInput):
    rfd_batch_size: int = Field(default=1, description="RFDiffusion batch size")
    mpnn_num_seqs: int = Field(default=1, description="Number of MPNN sequences per backbone")
    mpnn_temperature: float = Field(default=0.1, description="MPNN sampling temperature")

class RFDiffusionTool(BaseTool):
    name: str = "rfdiffusion"
    description: str = "Generate binders using RFDiffusion + ProteinMPNN. Good for general backbone generation."
    args_schema: type[BaseModel] = RFDiffusionInput
    core: ProteinDesignCore = Field(exclude=True)

    def _run(self, **kwargs) -> str:
        return self.core.design_rfdiffusion(process_kwargs(kwargs))
