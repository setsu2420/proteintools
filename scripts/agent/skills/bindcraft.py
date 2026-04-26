from typing import Optional
from pydantic import Field, BaseModel
from langchain.tools import BaseTool
from ..core import ProteinDesignCore
from .base import BaseToolInput, process_kwargs

class BindCraftInput(BaseToolInput):
    bindcraft_filters: Optional[str] = Field(None, description="Path to BindCraft filter settings")
    bindcraft_advanced: Optional[str] = Field(None, description="Path to BindCraft advanced settings")

class BindCraftTool(BaseTool):
    name: str = "bindcraft"
    description: str = "Generate binders using BindCraft pipeline. Highly optimized for high-affinity binders."
    args_schema: type[BaseModel] = BindCraftInput
    core: ProteinDesignCore = Field(exclude=True)

    def _run(self, **kwargs) -> str:
        return self.core.design_bindcraft(process_kwargs(kwargs))
