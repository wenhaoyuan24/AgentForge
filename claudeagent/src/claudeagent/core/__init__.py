"""Core module containing agent and configuration."""

__all__ = ["Config", "ClaudeAgent"]


def __getattr__(name: str):
    """Lazy load modules."""
    if name == "Config":
        from .config import Config
        return Config
    elif name == "ClaudeAgent":
        from .agent import ClaudeAgent
        return ClaudeAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

