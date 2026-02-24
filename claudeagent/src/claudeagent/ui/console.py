"""Console display management for agent output."""

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.spinner import Spinner
from rich.text import Text

# Global console instance
console = Console()


class AgentDisplay:
    """Manages the display of agent progress and output."""

    def __init__(self):
        """Initialize display manager."""
        self.printed_count = 0
        self.current_status = ""
        self.spinner = Spinner("dots", text="Thinking...")

    def update_status(self, status: str):
        """
        Update the status message.

        Args:
            status: New status message
        """
        self.current_status = status
        self.spinner = Spinner("dots", text=status)

    def print_assistant_message(self, content: str):
        """
        Print assistant message with Markdown formatting.

        Args:
            content: Message content to display
        """
        if content and content.strip():
            console.print(Panel(
                Markdown(content),
                title="Agent",
                border_style="green"
            ))

    def print_tool_call(self, tool_info: dict):
        """
        Print tool call information.

        Args:
            tool_info: Dictionary with 'name' and 'input' keys
        """
        tool_name = tool_info.get("name", "unknown")
        tool_args = tool_info.get("input", {})

        console.print(f"  [bold cyan]>> {tool_name}[/]")
        if tool_args:
            console.print(f"  [cyan]   args: {tool_args}[/]")

    def print_tool_result(self, result: str, max_length: int = 500):
        """
        Print tool execution result.

        Args:
            result: Result content to display
            max_length: Maximum length before truncation
        """
        # Truncate long results
        if isinstance(result, str) and len(result) > max_length:
            result = result[:max_length] + '\n  ...'

        console.print(f"  [bold cyan]✓ Tool result:[/]")
        console.print(f"  [cyan]{result}[/]")

    def print_message(self, msg, is_subagent: bool = False, subagent_name: str = None):
        """
        Print a message with formatting (backward compatibility).

        Args:
            msg: Message content (string or dict)
            is_subagent: Whether this is a subagent message
            subagent_name: Name of the subagent if applicable
        """
        if isinstance(msg, str):
            self.print_assistant_message(msg)
        elif isinstance(msg, dict):
            if msg.get("type") == "tool_use":
                self.print_tool_call(msg)
            elif msg.get("type") == "tool_result":
                self.print_tool_result(msg.get("content", ""))

    def print_error(self, error_message: str):
        """
        Print error message.

        Args:
            error_message: Error description
        """
        console.print(f"[bold red]Error: {error_message}[/]")

    def print_success(self, message: str = "Done"):
        """
        Print success message.

        Args:
            message: Success message
        """
        console.print(f"[bold green]✓ {message}[/]")

    def print_info(self, message: str):
        """
        Print informational message.

        Args:
            message: Info message
        """
        console.print(f"[bold blue]ℹ {message}[/]")
