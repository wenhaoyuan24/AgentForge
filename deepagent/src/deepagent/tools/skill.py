"""Skill invocation tool for Deep Agent.

This module provides a tool that allows agents to directly invoke skills,
similar to Claude Agent's Skill tool functionality.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Annotated
import yaml
from langchain_core.tools import tool

# Load skills base dir from config (same as agent.py)
_config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
_skills_base_dirs = [".claude/skills"]
if _config_path.exists():
    _config = yaml.safe_load(_config_path.read_text(encoding='utf-8'))
    _skills_dir = _config.get('SKILLS_DIR', '.claude/skills')
    if _skills_dir:
        _skills_base_dirs = [_skills_dir]


def _parse_skill_metadata(skill_path: Path) -> Dict[str, Any]:
    """Parse SKILL.md frontmatter to extract metadata."""
    try:
        content = skill_path.read_text(encoding='utf-8')
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                return frontmatter or {}
        return {}
    except Exception as e:
        return {"error": f"Failed to parse skill metadata: {str(e)}"}


def _find_skill_directory(skill_name: str, skills_base_dirs: list[str]) -> Optional[Path]:
    """Find the skill directory by name."""
    for base_dir in skills_base_dirs:
        base_path = Path(base_dir)
        if not base_path.exists():
            continue
        skill_dir = base_path / skill_name
        skill_md = skill_dir / "SKILL.md"
        if skill_md.exists():
            return skill_dir
    return None


def _read_skill_content(skill_dir: Path, query: Optional[str] = None) -> Dict[str, Any]:
    """Read skill content, optionally searching for query term."""
    skill_md = skill_dir / "SKILL.md"
    content = skill_md.read_text(encoding='utf-8')

    if query:
        # Search for relevant sections
        lines = content.split('\n')
        relevant_sections = []
        current_section = []
        in_relevant = False

        for line in lines:
            if line.startswith('#'):
                if current_section and in_relevant:
                    relevant_sections.append('\n'.join(current_section))
                current_section = [line]
                in_relevant = query.lower() in line.lower()
            else:
                current_section.append(line)
                if query.lower() in line.lower():
                    in_relevant = True

        if current_section and in_relevant:
            relevant_sections.append('\n'.join(current_section))

        if relevant_sections:
            return {
                "success": True,
                "content": '\n\n'.join(relevant_sections),
                "query": query,
                "found": len(relevant_sections)
            }

    return {
        "success": True,
        "content": content
    }


@tool
def skill(
    skill_name: Annotated[str, "Name of the skill to invoke"],
    query: Annotated[str, "Query or arguments for the skill"] = ""
) -> dict[str, Any]:
    """Invoke a skill to get specialized knowledge.

    This tool provides direct access to skills - specialized knowledge bases
    and workflows that extend agent capabilities.

    Args:
        skill_name: Name of the skill (e.g., 'planning-platform-knowledge')
        query: Optional query or arguments to pass to the skill

    Returns:
        Dictionary containing skill response
    """
    skill_dir = _find_skill_directory(skill_name, _skills_base_dirs)

    if skill_dir is None:
        return {
            "success": False,
            "error": f"Skill '{skill_name}' not found"
        }

    # Parse metadata
    skill_md = skill_dir / "SKILL.md"
    metadata = _parse_skill_metadata(skill_md)

    result = {
        "success": True,
        "skill": skill_name,
        "description": metadata.get("description", "")
    }

    # Read content
    content_result = _read_skill_content(skill_dir, query if query else None)
    result.update(content_result)

    return result
