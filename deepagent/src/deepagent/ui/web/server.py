"""FastAPI web server for deepagent"""

import asyncio
import json
import uuid
import sys
from pathlib import Path
from typing import Optional

# Add src to path to allow imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

from deepagent.core.config import Config
from deepagent.prompts import SYSTEM_PROMPT
from deepagent.storage import ConversationDB
from deepagent.tools import execute_command, execute_script
from deepagent.tools_loader import load_tools
from deepagent.tools.shell import shell_config


def create_app(config: Optional[Config] = None) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        config: Configuration object. If None, uses default config.

    Returns:
        Configured FastAPI application
    """
    if config is None:
        config = Config()

    app = FastAPI(title="DeepAgent", version="0.1.0")

    # Initialize database
    db = ConversationDB(config.database_path)

    # Serve HTML interface
    @app.get("/")
    async def get_interface():
        """Serve the web interface."""
        html_path = Path(__file__).parent / "templates" / "web_interface.html"
        with open(html_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(content=f.read())

    # REST API: Get conversation list
    @app.get("/api/conversations")
    async def list_conversations():
        """Get all conversations."""
        conversations = db.list_conversations()
        return {"conversations": conversations}

    # REST API: Create new conversation
    @app.post("/api/conversations")
    async def create_conversation_endpoint():
        """Create a new conversation."""
        conversation_id = str(uuid.uuid4())
        conversation = db.create_conversation(conversation_id)
        return conversation

    # REST API: Get conversation details
    @app.get("/api/conversations/{conversation_id}")
    async def get_conversation_endpoint(conversation_id: str):
        """Get conversation details and messages."""
        conversation = db.get_conversation(conversation_id)
        if conversation is None:
            return {"error": "Conversation not found"}, 404

        messages = db.get_messages(conversation_id)
        return {
            "conversation": conversation,
            "messages": messages
        }

    # REST API: Delete conversation
    @app.delete("/api/conversations/{conversation_id}")
    async def delete_conversation_endpoint(conversation_id: str):
        """Delete a conversation."""
        db.delete_conversation(conversation_id)
        return {"success": True}

    # WebSocket: Agent interaction
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """WebSocket endpoint for real-time agent interaction."""
        await websocket.accept()

        # Session variables
        conversation_id = None
        agent = None
        conversation_history = None

        try:
            while True:
                # Receive user request
                data = await websocket.receive_text()
                request_data = json.loads(data)

                action = request_data.get("action", "")
                prompt = request_data.get("prompt", "")
                conv_id = request_data.get("conversation_id", "")

                # Action: Switch or load existing conversation
                if action == "switch_conversation":
                    conversation_id = conv_id

                    # Load conversation history from database
                    stored_messages = db.get_messages(conversation_id)

                    # Rebuild conversation history from stored messages
                    conversation_history = [SystemMessage(content=SYSTEM_PROMPT)]
                    for msg in stored_messages:
                        if msg['role'] == 'human':
                            conversation_history.append(HumanMessage(content=msg['content']))
                        elif msg['role'] == 'ai':
                            conversation_history.append(AIMessage(content=msg['content']))

                    # Send history to client
                    await websocket.send_json({
                        "type": "conversation_switched",
                        "conversation_id": conversation_id,
                        "messages": stored_messages
                    })
                    continue

                # Action: Create new conversation
                if action == "new_conversation":
                    conversation_id = str(uuid.uuid4())
                    db.create_conversation(conversation_id)

                    # Initialize conversation history
                    conversation_history = [SystemMessage(content=SYSTEM_PROMPT)]

                    # Initialize empty conversation
                    await websocket.send_json({
                        "type": "conversation_created",
                        "conversation_id": conversation_id
                    })
                    continue

                # Action: Send message (requires active conversation)
                if action == "send_message" and prompt:
                    if not conversation_id or conversation_history is None:
                        await websocket.send_json({
                            "type": "error",
                            "content": "No active conversation. Please create or switch a conversation first."
                        })
                        continue

                    # Save user message to database
                    db.add_message(conversation_id, "human", prompt)

                    # Send status message
                    await websocket.send_json({
                        "type": "status",
                        "content": "Agent started..."
                    })

                    # Add user message to conversation history
                    user_message = HumanMessage(content=prompt)
                    conversation_history.append(user_message)

                    # Create or reuse agent
                    if agent is None:
                        # 注入 shell tools 的工作目录配置
                        shell_config.working_directory = config.workspace_path

                        agent = create_deep_agent(
                            model=ChatOpenAI(**config.model_config),
                            memory=[config.memory_path],
                            skills=[config.skills_path],
                            tools=load_tools(config.allowed_tools),
                            backend=FilesystemBackend(
                                root_dir=config.workspace_path,
                                virtual_mode=True
                            ),
                        )

                    # Variables for tracking streaming
                    seen_tool_calls_by_namespace = {}
                    ai_response_content = ""
                    current_ai_messages = []

                    # Run agent
                    try:
                        async for chunk in agent.astream(
                            {"messages": conversation_history},
                            config={"configurable": {"thread_id": conversation_id}},
                            stream_mode=["value", "messages"],
                            subgraphs=True,
                        ):
                            if not isinstance(chunk, tuple) or len(chunk) != 3:
                                continue

                            namespace, stream_mode, chunk_data = chunk
                            ns_key = tuple(namespace) if namespace else ()
                            is_main_agent = ns_key == ()
                            subagent_name = namespace[0] if namespace else None

                            if stream_mode == "messages":
                                if not isinstance(chunk_data, tuple) or len(chunk_data) != 2:
                                    continue

                                message, metadata = chunk_data

                                # Handle AIMessage
                                if isinstance(message, AIMessage):
                                    # Collect AI message to history (deduplicated)
                                    if message not in current_ai_messages:
                                        current_ai_messages.append(message)

                                    # Handle tool calls
                                    if hasattr(message, 'tool_calls') and message.tool_calls:
                                        # Save current AI content if any
                                        if ai_response_content:
                                            db.add_message(conversation_id, "ai", ai_response_content)
                                            ai_response_content = ""

                                            # Check if we should update title (first AI response)
                                            stored_messages = db.get_messages(conversation_id)
                                            human_ai_messages = [m for m in stored_messages if m['role'] in ['human', 'ai']]
                                            if len(human_ai_messages) == 2:
                                                title = prompt[:30] if len(prompt) <= 30 else prompt[:27] + "..."
                                                db.update_conversation_title(conversation_id, title)

                                        # Initialize namespace tracking
                                        if ns_key not in seen_tool_calls_by_namespace:
                                            seen_tool_calls_by_namespace[ns_key] = set()

                                        # Process and save each tool call
                                        for tool_call in message.tool_calls:
                                            # Handle both dict and object formats
                                            if isinstance(tool_call, dict):
                                                tool_id = tool_call.get('id', '')
                                                tool_name = tool_call.get('name', 'unknown')
                                                tool_args = tool_call.get('args', {})
                                            else:
                                                # Tool call is an object (e.g., ToolCall)
                                                tool_id = getattr(tool_call, 'id', '')
                                                tool_name = getattr(tool_call, 'name', 'unknown')
                                                tool_args = getattr(tool_call, 'args', {})

                                            # Create unique identifier for deduplication
                                            # Use tool_id if available, otherwise use name+args
                                            if tool_id:
                                                unique_key = tool_id
                                            else:
                                                unique_key = f"{tool_name}:{json.dumps(tool_args, sort_keys=True)}"

                                            # Avoid duplicate tool calls
                                            if unique_key in seen_tool_calls_by_namespace[ns_key]:
                                                continue
                                            seen_tool_calls_by_namespace[ns_key].add(unique_key)

                                            # Save tool_call to database
                                            tool_call_content = f"Tool: {tool_name}\nArgs: {json.dumps(tool_args)}"
                                            db.add_message(conversation_id, "tool_call", tool_call_content)

                                            # Send tool_call to client
                                            await websocket.send_json({
                                                "type": "tool_call",
                                                "tool_name": tool_name,
                                                "args": tool_args,
                                                "is_subagent": not is_main_agent,
                                                "subagent_name": subagent_name
                                            })
                                            break  # Only send first new tool call
                                        continue

                                    # Handle text content - support both content_blocks and simple content
                                    if hasattr(message, 'content_blocks') and message.content_blocks:
                                        for block in message.content_blocks:
                                            if isinstance(block, dict) and block.get('type') == 'text':
                                                text = block.get('text', '')
                                                if text:
                                                    ai_response_content += text
                                                    await websocket.send_json({
                                                        "type": "ai_message_chunk",
                                                        "content": text,
                                                        "is_subagent": not is_main_agent,
                                                        "subagent_name": subagent_name
                                                    })
                                    elif hasattr(message, 'content') and message.content:
                                        content = message.content
                                        # Handle list content format
                                        if isinstance(content, list):
                                            text_parts = [
                                                p.get("text", "")
                                                for p in content
                                                if isinstance(p, dict) and p.get("type") == "text"
                                            ]
                                            content = "\n".join(text_parts)

                                        if isinstance(content, str) and content.strip():
                                            ai_response_content += content
                                            await websocket.send_json({
                                                "type": "ai_message_chunk",
                                                "content": content,
                                                "is_subagent": not is_main_agent,
                                                "subagent_name": subagent_name
                                            })

                                # Handle ToolMessage
                                elif isinstance(message, ToolMessage):
                                    tool_name = getattr(message, 'name', 'unknown')
                                    tool_content = str(message.content)

                                    # Save full tool result to database
                                    tool_result_content = f"Tool: {tool_name}\nResult:\n{tool_content}"
                                    db.add_message(conversation_id, "tool_result", tool_result_content)

                                    # Send truncated version to client (500 char limit)
                                    display_content = tool_content
                                    if len(display_content) > 500:
                                        display_content = display_content[:500] + '\n...'

                                    await websocket.send_json({
                                        "type": "tool_result",
                                        "tool_name": tool_name,
                                        "content": display_content,
                                        "is_subagent": not is_main_agent,
                                        "subagent_name": subagent_name
                                    })

                        # Save any remaining AI response content to database
                        if ai_response_content:
                            db.add_message(conversation_id, "ai", ai_response_content)

                        # Add AI message to conversation history
                        if current_ai_messages:
                            conversation_history.append(current_ai_messages[-1])

                        # Update conversation title if not already updated
                        stored_messages = db.get_messages(conversation_id)
                        human_ai_messages = [m for m in stored_messages if m['role'] in ['human', 'ai']]
                        if len(human_ai_messages) == 2:
                            # Check if title is still default "新对话"
                            conversation = db.get_conversation(conversation_id)
                            if conversation and conversation['title'] == '新对话':
                                title = prompt[:30] if len(prompt) <= 30 else prompt[:27] + "..."
                                db.update_conversation_title(conversation_id, title)

                        # Send completion message
                        await websocket.send_json({
                            "type": "complete",
                            "content": "Done!"
                        })

                    except Exception as e:
                        await websocket.send_json({
                            "type": "error",
                            "content": f"Error running agent: {str(e)}"
                        })
                        print(f"Agent error: {str(e)}")

        except WebSocketDisconnect:
            print(f"Client disconnected: {conversation_id}")
        except Exception as e:
            print(f"WebSocket error: {str(e)}")
            try:
                await websocket.send_json({
                    "type": "error",
                    "content": f"WebSocket error: {str(e)}"
                })
            except:
                pass

    return app


if __name__ == "__main__":
    import uvicorn

    app = create_app()
    uvicorn.run(app, host="0.0.0.0", port=8000)
