import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
PROMPTS_DIR = BASE_DIR / "prompts" / "targets"
SKILLS_DIR = BASE_DIR / "skills"

class PromptManager:
    @staticmethod
    def get_target_prompt(target_name):
        if not target_name:
            return ""
        prompt_file = PROMPTS_DIR / f"{target_name.upper()}.md"
        if prompt_file.exists():
            return prompt_file.read_text()
        return ""

    @staticmethod
    def get_all_skills_context():
        context = "# Available Skills and Workflows\n\n"
        for skill_dir in SKILLS_DIR.iterdir():
            if skill_dir.is_dir():
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    context += f"## {skill_dir.name.upper()}\n"
                    context += skill_file.read_text() + "\n\n"
        return context

    @staticmethod
    def build_system_prompt(target_name=None):
        base_prompt = "You are an expert protein design assistant. Understand user requirements and use the appropriate tool to generate protein binders.\n\n"
        base_prompt += PromptManager.get_all_skills_context()
        
        target_prompt = PromptManager.get_target_prompt(target_name)
        if target_prompt:
            base_prompt += "\n# Specific Instructions for Current Target\n" + target_prompt
            
        return base_prompt
