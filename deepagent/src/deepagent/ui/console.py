"""Console UI for deepagent."""

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.spinner import Spinner
from rich.text import Text
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

console = Console()


class AgentDisplay:
    """Manages the display of agent progress."""

    def __init__(self):
        self.printed_count = 0
        self.current_status = ""
        self.spinner = Spinner("dots", text="Thinking...")

    def update_status(self, status: str):
        """Update the current status message."""
        self.current_status = status
        self.spinner = Spinner("dots", text=status)

    def print_message(self, msg, is_subagent=False, subagent_name=None):
        """Print a message with nice formatting.

        Args:
            msg: Message to print (HumanMessage, AIMessage, or ToolMessage)
            is_subagent: Whether this message is from a subagent
            subagent_name: Name of the subagent (if applicable)
        """
        if isinstance(msg, HumanMessage):
            console.print(Panel(str(msg.content), title="You", border_style="blue"))

        elif isinstance(msg, AIMessage):
            content = msg.content
            if isinstance(content, list):
                text_parts = [p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"]
                content = "\n".join(text_parts)

            if content and content.strip():
                if is_subagent and subagent_name:
                    # 子任务的输出用不同的样式
                    console.print(Panel(
                        Markdown(content),
                        title=f"🤖 Task: {subagent_name}",
                        border_style="cyan",
                        padding=(0, 1)
                    ))
                else:
                    console.print(Panel(Markdown(content), title="Agent", border_style="green"))

            if msg.tool_calls:
                for tc in msg.tool_calls:
                    name = tc.get("name", "unknown")
                    args = tc.get("args", {})

                    if is_subagent and subagent_name:
                        console.print(f"  [dim cyan][{subagent_name}] >> {name}[/]")
                        if args:
                            console.print(f"  [dim cyan]     args: {args}[/]")
                    else:
                        console.print(f"  [bold cyan]>> {name}[/]")
                        if args:
                            console.print(f"  [cyan]   args: {args}[/]")

        elif isinstance(msg, ToolMessage):
            # 获取工具名称
            tool_name = getattr(msg, 'name', None)
            content = msg.content

            # 如果是 read_file 或 ls 工具,只显示前三行
            if tool_name in ['read_file', 'ls', 'execute_command', 'execute_script', 'skill'] and isinstance(content, str):
                content = content[:500] + '\n  ...' if len(content) > 500 else content

            if is_subagent and subagent_name:
                console.print(f"  [dim cyan][{subagent_name}] ✓ Tool completed[/]")
            else:
                console.print(f"  [bold cyan]✓ {content}[/]")
