"""Configuration management for deepagent."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List


class Config:
    """Configuration manager for deepagent."""

    def __init__(self, config_path: str = None):
        """Initialize configuration.

        Args:
            config_path: Path to config.yaml file. If None, uses default path.
        """
        if config_path is None:
            # Default: config/config.yaml relative to project root
            project_root = Path(__file__).parent.parent.parent.parent
            config_path = project_root / "config" / "config.yaml"

        self.config_path = Path(config_path)
        # Store config file's parent directory for resolving relative paths
        self.config_dir = self.config_path.parent.parent.resolve()
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    @property
    def workspace_path(self) -> str:
        """Get workspace path (parent directory of deepagent, i.e., ebm_infra)."""
        # workspace_path is the parent directory of deepagent
        # config_dir is /path/to/deepagent (the deepagent directory)
        # so we need to get the parent of config_dir
        return str(self.config_dir.parent.resolve())

    @property
    def model_config(self) -> Dict[str, Any]:
        """Get model configuration."""
        return self._config.get('model_config', {})

    @property
    def memory_path(self) -> str:
        """Get memory file path (relative to workspace_path).

        The path in config should already be relative to workspace.
        e.g., "deepagent/AGENTS.md"
        """
        return self._config.get('MEMORY_PATH', 'deepagent/AGENTS.md')

    @property
    def skills_path(self) -> str:
        """Get skills directory path (relative to workspace_path).

        The path in config should already be relative to workspace.
        e.g., "deepagent/skills"
        """
        return self._config.get('SKILLS_DIR', 'deepagent/skills')

    @property
    def allowed_tools(self) -> List[str]:
        """Get list of allowed tools."""
        return self._config.get('allowed_tools', ['execute_command', 'execute_script'])

    @property
    def database_path(self) -> str:
        """Get database file path (relative to workspace_path).

        The path in config should already be relative to workspace.
        e.g., "deepagent/data/conversations.db"
        """
        return self._config.get('database_path', 'deepagent/data/conversations.db')

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value
        """
        return self._config.get(key, default)

