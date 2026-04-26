from pathlib import Path
from collections import OrderedDict
import copy

BASE_DIR = Path(__file__).resolve().parents[2]
EXAMPLE_DIR = BASE_DIR / "example"

TARGET_PRESETS = {
    "8TCG": {
        "chains": ["A", "B", "C"],
        "hotspots": {"A": [150], "B": [150]},
        "file": "8TCG.pdb",
        "variants": {
            "bindcraft": "8TCG_pruned.pdb",
            "boltzgen": "8TCG_pruned.cif",
            "pxdesign": "8TCG_pruned.cif",
        }
    },
    "5C3T_18-132": {
        "chains": ["A"],
        "hotspots": {"A": [63, 65, 66, 67, 68]},
        "file": "5C3T_18-132.pdb",
    }
}

def get_target_preset(target_name):
    return TARGET_PRESETS.get(target_name.upper())

def resolve_target_file(target_name, tool_name, custom_file=None):
    if custom_file:
        return Path(custom_file).resolve()
    preset = get_target_preset(target_name)
    if not preset:
        return None
    filename = preset.get("variants", {}).get(tool_name, preset["file"])
    return EXAMPLE_DIR / "target" / filename
