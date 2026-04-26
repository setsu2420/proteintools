from ..core import ProteinDesignCore
from .boltzgen import BoltzGenTool
from .pxdesign import PXDesignTool
from .bindcraft import BindCraftTool
from .rfdiffusion import RFDiffusionTool

def get_tools(dry_run=False):
    core = ProteinDesignCore(dry_run=dry_run)
    return [
        RFDiffusionTool(core=core),
        BoltzGenTool(core=core),
        BindCraftTool(core=core),
        PXDesignTool(core=core),
    ]
