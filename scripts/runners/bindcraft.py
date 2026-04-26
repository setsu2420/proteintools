import json
import os
import shlex
from pathlib import Path
from .base import BaseRunner
from ..core.utils import BASE_DIR, EXAMPLE_DIR, TOOLS_DIR, get_venv_path, relpath

class BindCraftRunner(BaseRunner):
    def prepare_config(self):
        self.output_dir = self.resolve_output_dir()
        os.makedirs(self.output_dir, exist_ok=True)
        self.target_chains = "A" # To be resolved
        
        template_path = EXAMPLE_DIR / "8tcg_bindcraft.json"
        with open(template_path, 'r') as f:
            config = json.load(f)
            
        # Customize settings config
        if self.preset:
            config["starting_pdb"] = str(Path(self.args.target_file).absolute())
            config["chains"] = ",".join(self.target_chains)
            
            # Map hotspots
            hotspot_strs = []
            for chain_id, res_list in self.hotspots.items():
                for res_id in res_list:
                    hotspot_strs.append(f"{chain_id}{res_id}")
            config["target_hotspot_residues"] = ",".join(hotspot_strs)
            
            # Parse length
            if "-" in self.args.length:
                lmin, lmax = self.args.length.split("-")
                config["lengths"] = [int(lmin), int(lmax)]
            else:
                config["lengths"] = [int(self.args.length), int(self.args.length)]

        config["number_of_final_designs"] = getattr(self.args, 'bindcraft_num_designs', 100)
        config["max_trajectories"] = self.args.trajectories
        config["design_path"] = str(self.output_dir) + "/"
        
        self.config_path = Path(self.output_dir) / "bindcraft_settings.json"
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=4)

        # Handle advanced settings override
        advanced_template = getattr(self.args, 'bindcraft_advanced', None) or (EXAMPLE_DIR / "8tcg_advanced_optimized.json")
        with open(advanced_template, 'r') as f:
            adv_config = json.load(f)
        
        # Override for high-throughput sampling
        adv_config["num_seqs"] = getattr(self.args, 'bindcraft_num_seqs', 100)
        adv_config["max_mpnn_sequences"] = getattr(self.args, 'bindcraft_max_mpnn_sequences', 100)
        adv_config["max_trajectories"] = self.args.trajectories # In advanced too? No, usually in settings.
        
        self.advanced_config_path = Path(self.output_dir) / "bindcraft_advanced.json"
        with open(self.advanced_config_path, 'w') as f:
            json.dump(adv_config, f, indent=4)
            
    def build_command(self):
        python_bin = get_venv_path("bindcraft")
        bindcraft_filters = getattr(self.args, 'bindcraft_filters', None) or (BASE_DIR / "scripts" / "no_filters.json")
        
        cmd = (
            f"{relpath(python_bin)} -u {relpath(TOOLS_DIR / 'BindCraft' / 'bindcraft.py')} "
            f"--settings {relpath(self.config_path)} "
            f"--filters {relpath(bindcraft_filters)} "
            f"--advanced {relpath(self.advanced_config_path)}"
        )
        return cmd

    def get_analysis_command(self):
        # BindCraft performs its own Rosetta analysis, but we can append our standardized one too
        return self.run_analysis(self.output_dir)

    def resolve_output_dir(self):
        from ..core.utils import OUTPUT_DIR, datetime
        if self.args.output_dir:
            return Path(self.args.output_dir)
        run_tag = datetime.datetime.now().strftime("run_%Y%m%d_%H%M%S")
        return OUTPUT_DIR / "bindcraft" / run_tag
