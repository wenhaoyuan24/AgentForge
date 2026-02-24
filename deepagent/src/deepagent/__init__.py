"""DeepAgent - An intelligent automation agent for development tasks."""

__version__ = "0.1.0"

# Lazy imports to avoid heavy dependencies at import time
def __getattr__(name):
    """Lazy load modules on attribute access."""
    if name == "Config":
        from deepagent.core.config import Config
        return Config
    elif name == "DeepAgent":
        from deepagent.core.agent import DeepAgent
        return DeepAgent
    elif name == "AgentDisplay":
        from deepagent.ui.console import AgentDisplay
        return AgentDisplay
    elif name == "console":
        from deepagent.ui.console import console
        return console
    elif name == "ConversationDB":
        from deepagent.storage.database import ConversationDB
        return ConversationDB
    elif name == "execute_command":
        from deepagent.tools.shell import execute_command
        return execute_command
    elif name == "execute_script":
        from deepagent.tools.shell import execute_script
        return execute_script
    elif name == "SYSTEM_PROMPT":
        from deepagent.prompts.system_prompt import SYSTEM_PROMPT
        return SYSTEM_PROMPT
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "Config",
    "DeepAgent",
    "AgentDisplay",
    "console",
    "ConversationDB",
    "execute_command",
    "execute_script",
    "SYSTEM_PROMPT",
]
