"""Core module for deepagent."""

# Lazy imports to avoid loading heavy dependencies
from .config import Config

# Agent is loaded lazily
__all__ = ["Config", "DeepAgent"]

def __getattr__(name):
    """Lazy load DeepAgent."""
    if name == "DeepAgent":
        from .agent import DeepAgent
        return DeepAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
