import json
import math
import os
import shlex
from pathlib import Path
from .base import BaseRunner
from ..core.utils import BASE_DIR, EXAMPLE_DIR, slugify_name, get_venv_path, relpath

class RFDiffusionRunner(BaseRunner):
    def prepare_config(self):
        self.output_dir = self.resolve_output_dir()
        self.mpnn_output_dir = Path(self.output_dir) / "mpnn"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Load template
        template_path = EXAMPLE_DIR / "8tcg_rfd3.json"
        with open(template_path, 'r') as f:
            config = json.load(f)

        spec_name = list(config.keys())[0]
        spec_config = config[spec_name]
        
        # Customize config based on args
        if self.preset:
            spec_config["input"] = str(Path(self.args.target_file).absolute())
            
            # Build contig: [length],/0,[chain1][start]-[end],[chain2][start]-[end]...
            # For 5C3T, it's Chain A, 18-132. 
            # In a real app we'd parse the PDB for ranges, but for now we follow the preset chains.
            # Assume we use the full range of the provided PDB for these chains.
            # (Simplified: assume A18-132 for 5C3T, A1-440 for 8TCG)
            if self.args.target == "5C3T_18-132":
                target_contig = "A18-132"
            else:
                target_contig = ",".join([f"{c}1-999" for c in self.target_chains]) # Dummy wide range
            
            spec_config["contig"] = f"{self.args.length},/0,{target_contig}"
            
            # Map hotspots
            new_hotspots = {}
            for chain_id, res_list in self.hotspots.items():
                for res_id in res_list:
                    new_hotspots[f"{chain_id}{res_id}"] = "CA"
            spec_config["select_hotspots"] = new_hotspots

        self.config_path = Path(self.output_dir) / "rfd3_input.json"
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=4)
        
    def build_command(self):
        rfd_python = get_venv_path("rfdiffusion")
        rfd_entry = BASE_DIR / "env" / "rfd3_venv" / "bin" / "rfd3"
        mpnn_python = get_venv_path("bindcraft")
        mpnn_script = BASE_DIR / "scripts" / "rfdiffusion_mpnn.py"
        
        diffusion_batch_size = min(self.args.trajectories, self.args.rfd_batch_size)
        n_batches = math.ceil(self.args.trajectories / diffusion_batch_size)

        rfd_cmd = (
            f"{shlex.quote(relpath(rfd_python))} -u {shlex.quote(relpath(rfd_entry))} "
            f"out_dir={shlex.quote(relpath(self.output_dir))} "
            f"diffusion_batch_size={diffusion_batch_size} "
            f"n_batches={n_batches} "
            f"inputs={shlex.quote(relpath(self.config_path))}"
        )
        
        mpnn_cmd = (
            f"{shlex.quote(relpath(mpnn_python))} -u {shlex.quote(relpath(mpnn_script))} "
            f"--input_dir {shlex.quote(relpath(self.output_dir))} "
            f"--output_dir {shlex.quote(relpath(self.mpnn_output_dir))} "
            f"--num_seqs {self.args.mpnn_num_seqs} "
            f"--sampling_temp {self.args.mpnn_temperature}"
        )
        
        return f"{rfd_cmd} && {mpnn_cmd}"

    def get_analysis_command(self):
        # Analysis runs on the MPNN output
        return self.run_analysis(self.mpnn_output_dir)

    def resolve_output_dir(self):
        from ..core.utils import OUTPUT_DIR, datetime
        if self.args.output_dir:
            return Path(self.args.output_dir)
        run_tag = datetime.datetime.now().strftime("run_%Y%m%d_%H%M%S")
        return OUTPUT_DIR / "rfdiffusion" / run_tag
