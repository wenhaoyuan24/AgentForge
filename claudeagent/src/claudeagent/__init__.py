"""ClaudeAgent - Claude Agent SDK implementation."""

__version__ = "1.0.0"

__all__ = [
    "Config",
    "ClaudeAgent",
    "console",
    "AgentDisplay",
    "SYSTEM_PROMPT",
    "PromptLoader",
    "ConversationDatabase",
]


def __getattr__(name: str):
    """Lazy load modules to avoid import errors when dependencies are missing."""
    if name == "Config":
        from .core import Config
        return Config
    elif name == "ClaudeAgent":
        from .core import ClaudeAgent
        return ClaudeAgent
    elif name == "console":
        from .ui import console
        return console
    elif name == "AgentDisplay":
        from .ui import AgentDisplay
        return AgentDisplay
    elif name == "SYSTEM_PROMPT":
        from .prompts import SYSTEM_PROMPT
        return SYSTEM_PROMPT
    elif name == "PromptLoader":
        from .prompts import PromptLoader
        return PromptLoader
    elif name == "ConversationDatabase":
        from .storage import ConversationDatabase
        return ConversationDatabase
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

