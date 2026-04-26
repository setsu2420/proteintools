from typing import Optional
from pydantic import Field, BaseModel
from langchain.tools import BaseTool
from ..core import ProteinDesignCore
from .base import BaseToolInput, process_kwargs

class BoltzGenInput(BaseToolInput):
    boltz_protocol: str = Field(default="protein-anything", description="BoltzGen run protocol")
    boltz_diffusion_batch_size: Optional[int] = Field(None, description="BoltzGen diffusion batch size")

class BoltzGenTool(BaseTool):
    name: str = "boltzgen"
    description: str = "Generate binders using BoltzGen. Fast and integrated sampling."
    args_schema: type[BaseModel] = BoltzGenInput
    core: ProteinDesignCore = Field(exclude=True)

    def _run(self, **kwargs) -> str:
        return self.core.design_boltzgen(process_kwargs(kwargs))
