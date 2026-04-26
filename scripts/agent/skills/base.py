from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class TargetParams(BaseModel):
    target: str = Field(default="5C3T_18-132", description="Target name or identifier")
    target_file: Optional[str] = Field(None, description="Path to custom target file")
    target_chains: Optional[str] = Field(None, description="Comma-separated chains to keep, e.g. 'A,B'")
    hotspots: Optional[str] = Field(None, description="Comma-separated hotspot residues, e.g. 'A150,B150'")

class BaseToolInput(BaseModel):
    target_params: Optional[TargetParams] = Field(default_factory=TargetParams)
    length: str = Field(default="50-70", description="Binder length, e.g. '50' or '50-70'")
    trajectories: int = Field(default=4, description="Number of designs to generate")
    gpu: int = Field(default=0, description="GPU ID to use")
    nohup: bool = Field(default=False, description="Whether to run in background")
    overrides: Optional[List[str]] = Field(None, description="Config overrides in path=value format")

def process_kwargs(kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Helper to convert Pydantic models in kwargs to dicts."""
    processed = {}
    for k, v in kwargs.items():
        if hasattr(v, "model_dump"):
            processed[k] = v.model_dump()
        elif hasattr(v, "dict"):
            processed[k] = v.dict()
        else:
            processed[k] = v
    return processed
