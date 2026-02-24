"""Configuration management module."""

import os
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml


class Config:
    """Configuration loader and manager."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            config_path: Path to config.yaml file. If None, uses default location.
        """
        if config_path is None:
            # Use default location relative to this file
            default_config_dir = Path(__file__).parent.parent.parent.parent / "config"
            config_path = str(default_config_dir / "config.yaml")

        self.config_path = config_path
        # Store claudeagent directory (parent of config directory)
        self.config_dir = Path(config_path).parent.parent.resolve()
        self._config = self._load_config(config_path)

    def _load_config(self, path: str) -> Dict[str, Any]:
        """Load YAML configuration file."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"Configuration file not found: {path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if config is None:
                    config = {}
                return config
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML configuration: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key (supports dot notation).

        Args:
            key: Configuration key (e.g., 'model_config.model')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value

    @property
    def workspace_path(self) -> str:
        """Get workspace path (parent directory of claudeagent, i.e., ebm_infra)."""
        # workspace_path is the parent directory of claudeagent
        # config_dir is /path/to/claudeagent (the claudeagent directory)
        # so we need to get the parent of config_dir
        return str(self.config_dir.parent.resolve())

    @property
    def model(self) -> str:
        """Get model name."""
        return self.get('model_config.model', 'claude-sonnet-4.5')

    @property
    def permission_mode(self) -> str:
        """Get permission mode."""
        return self.get('model_config.permission_mode', 'default')

    @property
    def allowed_tools(self) -> List[str]:
        """Get list of allowed tools."""
        return self.get('allowed_tools', [
            'Read', 'Edit', 'Glob', 'Grep', 'WebSearch', 'Bash'
        ])

    @property
    def database_path(self) -> str:
        """Get database file path (relative path)."""
        return self.get('storage.database_path', 'claudeagent/data/conversations.db')

    @property
    def log_level(self) -> str:
        """Get logging level."""
        return self.get('logging.level', 'INFO')

    def to_dict(self) -> Dict[str, Any]:
        """Get all configuration as dictionary."""
        return self._config.copy()
