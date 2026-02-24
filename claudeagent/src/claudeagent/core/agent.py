"""Core agent module with streaming display."""

import asyncio
import os
from typing import Optional
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage, SandboxSettings
from claude_agent_sdk.types import TextBlock, ThinkingBlock, ToolUseBlock, ToolResultBlock
from rich.live import Live

from .config import Config
from ..prompts import SYSTEM_PROMPT, PromptLoader
from ..ui.console import console, AgentDisplay
from ..storage import ConversationDatabase


class ClaudeAgent:
    """Main agent class for interacting with Claude Agent SDK."""

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize Claude Agent.

        Args:
            config: Configuration object. If None, loads default config.
        """
        self.config = config or Config()

        # Initialize prompt loader
        self.prompt_loader = PromptLoader(
            workspace_path=self.config.workspace_path
        )

        # Build complete system prompt
        self.system_prompt = self.prompt_loader.build_system_prompt(SYSTEM_PROMPT)
        # Initialize display
        self.display = AgentDisplay()

        # Initialize database (optional)
        self.db = None
        if self.config.database_path:
            try:
                # Convert relative database path to absolute path based on workspace
                db_abs_path = os.path.join(
                    self.config.workspace_path,
                    self.config.database_path
                )
                self.db = ConversationDatabase(db_abs_path)
            except Exception as e:
                console.print(f"[yellow]Warning: Failed to initialize database: {e}[/]")

        # Create agent options
        self.agent_options = ClaudeAgentOptions(
            system_prompt=self.system_prompt,
            allowed_tools=self.config.allowed_tools,
            permission_mode=self.config.permission_mode,
            model=self.config.model,
            cwd=self.config.workspace_path,
            setting_sources=["project"]
        )

    async def run(self, prompt: str) -> None:
        """
        Run the agent with a given prompt.

        Args:
            prompt: User prompt to process
        """
        # Create conversation record
        conversation_id = None
        if self.db:
            conversation_id = self.db.create_conversation(
                prompt=prompt,
                model=self.config.model
            )
            self.db.add_message(conversation_id, "user", prompt, "text")

        console.print()

        # Track streaming state
        current_text = ""

        # Start live display
        with Live(self.display.spinner, console=console, refresh_per_second=10, transient=True) as live:
            try:
                # Stream agent responses
                async for message in query(
                    prompt=prompt,
                    options=self.agent_options
                ):
                    # Handle AssistantMessage
                    if isinstance(message, AssistantMessage):
                        for block in message.content:
                            # Handle text blocks
                            if isinstance(block, TextBlock):
                                current_text += block.text

                            # Handle thinking blocks (optional: can display or skip)
                            elif isinstance(block, ThinkingBlock):
                                # Skip thinking blocks or display them differently
                                pass

                            # Handle tool use blocks
                            elif isinstance(block, ToolUseBlock):
                                # Flush any pending text first
                                if current_text.strip():
                                    live.stop()
                                    self.display.print_assistant_message(current_text)
                                    if self.db and conversation_id:
                                        self.db.add_message(conversation_id, "assistant", current_text, "text")
                                    current_text = ""
                                    live.start()
                                    live.update(self.display.spinner)

                                # Print tool call
                                live.stop()
                                tool_info = {
                                    "name": block.name,
                                    "input": block.input
                                }
                                self.display.print_tool_call(tool_info)
                                if self.db and conversation_id:
                                    self.db.add_message(
                                        conversation_id,
                                        "tool",
                                        f"Tool: {block.name}\nInput: {block.input}",
                                        "tool_use"
                                    )
                                live.start()
                                live.update(self.display.spinner)

                            # Handle tool result blocks
                            elif isinstance(block, ToolResultBlock):
                                live.stop()
                                result_content = block.content
                                if isinstance(result_content, list):
                                    result_content = str(result_content)
                                self.display.print_tool_result(result_content or "")
                                if self.db and conversation_id:
                                    self.db.add_message(
                                        conversation_id,
                                        "tool",
                                        result_content or "",
                                        "tool_result"
                                    )
                                live.start()
                                live.update(self.display.spinner)

                    # Handle ResultMessage (final message)
                    elif isinstance(message, ResultMessage):
                        # Flush any remaining text
                        if current_text.strip():
                            live.stop()
                            self.display.print_assistant_message(current_text)
                            if self.db and conversation_id:
                                self.db.add_message(conversation_id, "assistant", current_text, "text")
                            current_text = ""
                            live.start()
                            live.update(self.display.spinner)

            except Exception as e:
                live.stop()
                self.display.print_error(str(e))
                raise

        # Print final message if there's remaining text
        if current_text.strip():
            self.display.print_assistant_message(current_text)
            if self.db and conversation_id:
                self.db.add_message(conversation_id, "assistant", current_text, "text")

        console.print()
        self.display.print_success("Done!")

    def close(self):
        """Clean up resources."""
        if self.db:
            self.db.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
