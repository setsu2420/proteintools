import yaml
import os
import shlex
from pathlib import Path
from .base import BaseRunner
from ..core.utils import BASE_DIR, EXAMPLE_DIR, get_venv_path, relpath

class BoltzGenRunner(BaseRunner):
    def prepare_config(self):
        self.output_dir = self.resolve_output_dir()
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Load template
        template_path = EXAMPLE_DIR / "8tcg_boltz.yaml"
        with open(template_path, 'r') as f:
            config = yaml.safe_load(f)
            
        # Customize config based on args
        if self.args.target_file:
            # We want to replace the template entities with ones matching our target
            new_entities = []
            target_entity = {
                "file": {
                    "path": str(Path(self.args.target_file).absolute()),
                    "include": [{"chain": {"id": c}} for c in self.target_chains]
                }
            }
            new_entities.append(target_entity)
            
            # Add binder entity
            binder_entity = {
                "protein": {
                    "id": self.binder_chain,
                    "sequence": self.args.length
                }
            }
            new_entities.append(binder_entity)
            config["entities"] = new_entities

        self.config_path = Path(self.output_dir) / "boltzgen_input.yaml"
        with open(self.config_path, 'w') as f:
            yaml.dump(config, f)
            
    def build_command(self):
        python_bin = get_venv_path("boltzgen")
        boltz_bin = python_bin.parent / "boltzgen"
        cmd = (
            f"{relpath(python_bin)} -u {relpath(boltz_bin)} run {relpath(self.config_path)} "
            f"--output {relpath(self.output_dir)} "
            f"--protocol {self.args.boltz_protocol} "
            f"--num_designs {self.args.trajectories} "
            f"--inverse_fold_num_sequences {getattr(self.args, 'boltz_inverse_fold_num_sequences', 1)} "
            f"--no_subprocess"
        )
        return cmd

    def get_analysis_command(self):
        analysis_dir = Path(self.output_dir) / "final_ranked_designs" / "final_30_designs"
        return self.run_analysis(analysis_dir)

    def resolve_output_dir(self):
        from ..core.utils import OUTPUT_DIR, datetime
        if self.args.output_dir:
            return Path(self.args.output_dir)
        run_tag = datetime.datetime.now().strftime("run_%Y%m%d_%H%M%S")
        return OUTPUT_DIR / "boltzgen" / run_tag
