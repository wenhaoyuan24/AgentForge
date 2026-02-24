"""Prompts module for managing system prompts and context loading."""

__all__ = ["SYSTEM_PROMPT", "PromptLoader"]


def __getattr__(name: str):
    """Lazy load modules."""
    if name == "SYSTEM_PROMPT":
        from .system_prompt import SYSTEM_PROMPT
        return SYSTEM_PROMPT
    elif name == "PromptLoader":
        from .loader import PromptLoader
        return PromptLoader
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

