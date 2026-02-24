"""Main agent logic for deepagent."""

import asyncio
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

from deepagent.ui.console import AgentDisplay, console
from deepagent.prompts import SYSTEM_PROMPT
from deepagent.tools import execute_command, execute_script
from deepagent.tools.shell import shell_config
from deepagent.tools_loader import load_tools
from deepagent.core.config import Config


class DeepAgent:
    """Main DeepAgent orchestrator."""

    def __init__(self, config: Config = None):
        """Initialize DeepAgent.

        Args:
            config: Configuration object. If None, uses default config.
        """
        self.config = config or Config()
        self.display = AgentDisplay()
        self._agent = None

    def _create_agent(self):
        """Create the underlying deep agent."""
        if self._agent is None:
            # 注入 shell tools 的工作目录配置
            shell_config.working_directory = self.config.workspace_path

            self._agent = create_deep_agent(
                model=ChatOpenAI(**self.config.model_config),
                memory=[self.config.memory_path],
                skills=[self.config.skills_path],
                tools=load_tools(self.config.allowed_tools),
                backend=FilesystemBackend(
                    root_dir=self.config.workspace_path,
                    virtual_mode=True
                ),
            )
        return self._agent

    async def run(self, prompt: str) -> str:
        """Run the agent with the given prompt.

        Args:
            prompt: User prompt

        Returns:
            Agent response
        """
        agent = self._create_agent()
        console.print()

        # Dictionary to accumulate streaming text output
        pending_text_by_namespace = {}
        seen_tool_calls_by_namespace = {}

        # Agent execution loop
        from rich.live import Live
        with Live(self.display.spinner, console=console, refresh_per_second=10, transient=True) as live:
            async for chunk in agent.astream(
                {"messages": [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)]},
                config={"configurable": {"thread_id": "deepagent-demo"}},
                stream_mode=["value", "messages", "updates"],
                subgraphs=True,
            ):
                # When using multiple stream_mode, chunk is a (namespace, mode, data) tuple
                if not isinstance(chunk, tuple) or len(chunk) != 3:
                    continue

                namespace, current_stream_mode, data = chunk

                # Convert namespace to hashable key
                ns_key = tuple(namespace) if namespace else ()
                is_main_agent = ns_key == ()

                # Handle messages stream
                if current_stream_mode == "messages":
                    if not isinstance(data, tuple) or len(data) != 2:
                        continue

                    message, metadata = data

                    # Handle HumanMessage
                    if isinstance(message, HumanMessage):
                        # Flush pending text if any
                        if ns_key in pending_text_by_namespace and pending_text_by_namespace[ns_key]:
                            live.stop()
                            subagent_name = namespace[0] if namespace else None
                            full_msg = AIMessage(content=pending_text_by_namespace[ns_key])
                            self.display.print_message(full_msg, is_subagent=not is_main_agent, subagent_name=subagent_name)
                            pending_text_by_namespace[ns_key] = ""
                            live.start()
                            live.update(self.display.spinner)
                        continue

                    # Handle ToolMessage
                    if isinstance(message, ToolMessage):
                        # Flush pending text
                        if ns_key in pending_text_by_namespace and pending_text_by_namespace[ns_key]:
                            live.stop()
                            subagent_name = namespace[0] if namespace else None
                            full_msg = AIMessage(content=pending_text_by_namespace[ns_key])
                            self.display.print_message(full_msg, is_subagent=not is_main_agent, subagent_name=subagent_name)
                            pending_text_by_namespace[ns_key] = ""
                            live.start()
                            live.update(self.display.spinner)

                        # Print tool message
                        live.stop()
                        subagent_name = namespace[0] if namespace else None
                        self.display.print_message(message, is_subagent=not is_main_agent, subagent_name=subagent_name)
                        live.start()
                        live.update(self.display.spinner)
                        continue

                    # Handle AIMessage/AIMessageChunk
                    if isinstance(message, AIMessage):
                        # Handle tool calls
                        if hasattr(message, 'tool_calls') and message.tool_calls:
                            # Flush pending text
                            if ns_key in pending_text_by_namespace and pending_text_by_namespace[ns_key]:
                                live.stop()
                                subagent_name = namespace[0] if namespace else None
                                full_msg = AIMessage(content=pending_text_by_namespace[ns_key])
                                self.display.print_message(full_msg, is_subagent=not is_main_agent, subagent_name=subagent_name)
                                pending_text_by_namespace[ns_key] = ""
                                live.start()
                                live.update(self.display.spinner)

                            # Print new tool calls (avoid duplicates)
                            if ns_key not in seen_tool_calls_by_namespace:
                                seen_tool_calls_by_namespace[ns_key] = set()

                            for tc in message.tool_calls:
                                tc_id = tc.get('id', '')
                                if tc_id and tc_id not in seen_tool_calls_by_namespace[ns_key]:
                                    seen_tool_calls_by_namespace[ns_key].add(tc_id)
                                    live.stop()
                                    subagent_name = namespace[0] if namespace else None
                                    self.display.print_message(message, is_subagent=not is_main_agent, subagent_name=subagent_name)
                                    live.start()
                                    live.update(self.display.spinner)
                                    break  # Print only once
                            continue

                        # Accumulate text content (streaming)
                        if hasattr(message, 'content_blocks'):
                            for block in message.content_blocks:
                                if block.get('type') == 'text':
                                    text = block.get('text', '')
                                    if text:
                                        if ns_key not in pending_text_by_namespace:
                                            pending_text_by_namespace[ns_key] = ""
                                        pending_text_by_namespace[ns_key] += text
                        elif message.content:
                            # Handle complete message
                            content = message.content
                            if isinstance(content, list):
                                text_parts = [p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"]
                                content = "\n".join(text_parts)

                            if content and content.strip():
                                if ns_key not in pending_text_by_namespace:
                                    pending_text_by_namespace[ns_key] = ""
                                pending_text_by_namespace[ns_key] += content

                # Handle updates stream (e.g., todos, etc.)
                elif current_stream_mode == "updates":
                    pass

            # After loop, flush all pending text
            for ns_key, text in pending_text_by_namespace.items():
                if text.strip():
                    live.stop()
                    namespace_list = list(ns_key) if ns_key else []
                    subagent_name = namespace_list[0] if namespace_list else None
                    is_subagent = bool(ns_key)
                    full_msg = AIMessage(content=text)
                    self.display.print_message(full_msg, is_subagent=is_subagent, subagent_name=subagent_name)
                    live.start()
                    live.update(self.display.spinner)

        console.print()
        console.print("[bold green]✓ Done![/]")
        return "completed"
