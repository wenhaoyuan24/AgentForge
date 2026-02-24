"""Tools loader for dynamically loading tools based on configuration."""

from typing import List, Any
from deepagent.tools import execute_command, execute_script, skill


# Tool registry - maps tool names to tool functions
TOOL_REGISTRY = {
    "execute_command": execute_command,
    "execute_script": execute_script,
    "skill": skill,
    "web_search": {"type": "web_search"}
}


def load_tools(tool_names: List[str]) -> List[Any]:
    """Load tools based on the provided tool names.

    Args:
        tool_names: List of tool names to load (e.g., ['execute_command', 'execute_script'])

    Returns:
        List of tool functions

    Raises:
        ValueError: If a tool name is not found in the registry

    Examples:
        >>> tools = load_tools(['execute_command', 'execute_script'])
        >>> # tools now contains the actual tool functions
    """
    loaded_tools = []

    for tool_name in tool_names:
        if tool_name not in TOOL_REGISTRY:
            raise ValueError(
                f"Tool '{tool_name}' not found in registry. "
                f"Available tools: {list(TOOL_REGISTRY.keys())}"
            )
        loaded_tools.append(TOOL_REGISTRY[tool_name])

    return loaded_tools


def get_available_tools() -> List[str]:
    """Get list of all available tools in the registry.

    Returns:
        List of tool names
    """
    return list(TOOL_REGISTRY.keys())
