"""UI module for console display and interaction."""

__all__ = ["console", "AgentDisplay"]


def __getattr__(name: str):
    """Lazy load modules."""
    if name == "console":
        from .console import console
        return console
    elif name == "AgentDisplay":
        from .console import AgentDisplay
        return AgentDisplay
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

