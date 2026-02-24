"""Load memory files for agent context."""

import os
from pathlib import Path
from typing import Optional


class PromptLoader:
    """Loads and manages agent context from memory."""

    def __init__(self, workspace_path: str):
        """
        Initialize prompt loader.

        Args:
            workspace_path: Absolute workspace path (e.g., '/home/workflowagent/ebm_infra')
        """
        self.workspace_path = workspace_path

    def build_system_prompt(self, base_prompt: str) -> str:
            """
            Build complete system prompt with base prompt and memory.

            Args:
                base_prompt: Base system prompt

            Returns:
                Complete system prompt with all context
            """
            parts = [base_prompt]

            return "\n".join(parts)
