"""FastAPI web server for claudeagent"""

import asyncio
import json
import os
import uuid
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, ResultMessage
from claude_agent_sdk.types import TextBlock, ThinkingBlock, ToolUseBlock

from claudeagent.core.config import Config
from claudeagent.prompts import SYSTEM_PROMPT, PromptLoader
from claudeagent.storage import ConversationDatabase


def create_app(config: Optional[Config] = None) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        config: Configuration object. If None, uses default config.

    Returns:
        Configured FastAPI application
    """
    if config is None:
        config = Config()

    app = FastAPI(title="ClaudeAgent", version="0.1.0")

    # Initialize database with absolute path
    db_abs_path = os.path.join(config.workspace_path, config.database_path)
    db = ConversationDatabase(db_abs_path)

    # Initialize prompt loader
    prompt_loader = PromptLoader(
        workspace_path=config.workspace_path
    )

    # Build complete system prompt
    system_prompt = prompt_loader.build_system_prompt(SYSTEM_PROMPT)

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
        db.create_conversation(conversation_id=conversation_id)
        conversation = db.get_conversation(conversation_id)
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
        conversation_history = None
        sdk_client = None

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

                    # Close previous client if exists
                    if sdk_client is not None:
                        await sdk_client.disconnect()
                        sdk_client = None

                    # Load conversation history from database
                    stored_messages = db.get_messages(conversation_id)

                    # Rebuild conversation history from stored messages
                    conversation_history = []
                    for msg in stored_messages:
                        if msg['role'] == 'human':
                            conversation_history.append({
                                "role": "user",
                                "content": msg['content']
                            })
                        elif msg['role'] == 'ai':
                            conversation_history.append({
                                "role": "assistant",
                                "content": msg['content']
                            })

                    # Send history to client (for display only, no API replay)
                    await websocket.send_json({
                        "type": "conversation_switched",
                        "conversation_id": conversation_id,
                        "messages": stored_messages
                    })
                    continue

                # Action: Create new conversation
                if action == "new_conversation":
                    conversation_id = str(uuid.uuid4())
                    db.create_conversation(conversation_id=conversation_id)

                    # Close previous client if exists
                    if sdk_client is not None:
                        await sdk_client.disconnect()
                        sdk_client = None

                    # Initialize conversation history
                    conversation_history = []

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
                    conversation_history.append({
                        "role": "user",
                        "content": prompt
                    })

                    # Build enhanced system prompt with conversation context if history exists
                    enhanced_system_prompt = system_prompt
                    if len(conversation_history) > 1:  # Has previous messages
                        # Build conversation context from history (excluding current message)
                        context_lines = []
                        for msg in conversation_history[:-1]:  # Exclude current user message
                            role = "User" if msg['role'] == "user" else "Assistant"
                            # Limit each message to 300 chars for context
                            content = msg['content']
                            if len(content) > 300:
                                content = content[:297] + "..."
                            context_lines.append(f"{role}: {content}")

                        context_summary = "\n".join(context_lines)
                        enhanced_system_prompt = f"{system_prompt}\n\n---\nPrevious conversation context:\n{context_summary}\n---\n\nPlease consider the above conversation history when responding to the user's current message."

                    # Create agent options
                    agent_options = ClaudeAgentOptions(
                        system_prompt=enhanced_system_prompt,
                        allowed_tools=config.allowed_tools,
                        permission_mode=config.permission_mode,
                        model=config.model,
                        cwd=config.workspace_path,
                        setting_sources=["project"]
                    )

                    # Variables for tracking streaming
                    ai_response_content = ""
                    seen_tool_ids = set()

                    # Run agent
                    try:
                        # Create or reuse SDK client
                        if sdk_client is None:
                            sdk_client = ClaudeSDKClient(options=agent_options)
                            await sdk_client.connect()

                        # Send message through existing client to maintain history
                        await sdk_client.query(prompt)

                        # Process responses
                        async for message in sdk_client.receive_response():
                            message_type = type(message).__name__

                            # Handle AssistantMessage - AI responses
                            if message_type == "AssistantMessage":
                                for block in message.content:
                                    # Handle text blocks
                                    if isinstance(block, TextBlock):
                                        text = block.text
                                        if text and text.strip():
                                            ai_response_content += text
                                            await websocket.send_json({
                                                "type": "ai_message_chunk",
                                                "content": text,
                                                "is_subagent": False,
                                                "subagent_name": None
                                            })

                                    # Handle thinking blocks (skip)
                                    elif isinstance(block, ThinkingBlock):
                                        pass

                                    # Handle tool use blocks
                                    elif isinstance(block, ToolUseBlock):
                                        # Save current AI content if any
                                        if ai_response_content:
                                            db.add_message(conversation_id, "ai", ai_response_content)

                                            # Check if we should update title
                                            stored_messages = db.get_messages(conversation_id)
                                            human_ai_messages = [m for m in stored_messages if m['role'] in ['human', 'ai']]
                                            if len(human_ai_messages) == 2:
                                                title = prompt[:30] if len(prompt) <= 30 else prompt[:27] + "..."
                                                db.update_conversation_title(conversation_id, title)

                                            ai_response_content = ""

                                        tool_id = block.id
                                        tool_name = block.name
                                        tool_args = block.input

                                        # Avoid duplicate tool calls
                                        if tool_id in seen_tool_ids:
                                            continue
                                        seen_tool_ids.add(tool_id)

                                        # Save tool_call to database
                                        tool_call_content = f"Tool: {tool_name}\nArgs: {json.dumps(tool_args)}"
                                        db.add_message(conversation_id, "tool_call", tool_call_content)

                                        # Send tool_call to client
                                        await websocket.send_json({
                                            "type": "tool_call",
                                            "tool_name": tool_name,
                                            "args": tool_args,
                                            "is_subagent": False,
                                            "subagent_name": None
                                        })

                            # Handle UserMessage - Tool results
                            elif message_type == "UserMessage":
                                # Tool results are in UserMessage.tool_use_result
                                if hasattr(message, 'tool_use_result') and message.tool_use_result:
                                    tool_result = message.tool_use_result

                                    # Extract tool name from content or use default
                                    tool_name = "Tool"
                                    result_text = str(tool_result)

                                    # Save full tool result to database
                                    tool_result_content = f"Tool: {tool_name}\nResult:\n{result_text}"
                                    db.add_message(conversation_id, "tool_result", tool_result_content)

                                    # Send truncated version to client (500 char limit)
                                    display_content = result_text
                                    if len(display_content) > 500:
                                        display_content = display_content[:500] + '\n...'

                                    await websocket.send_json({
                                        "type": "tool_result",
                                        "tool_name": tool_name,
                                        "content": display_content,
                                        "is_subagent": False,
                                        "subagent_name": None
                                    })

                            # Handle ResultMessage - Final result (skip, we already showed the AI response)
                            elif message_type == "ResultMessage":
                                # ResultMessage contains the final result, but we already displayed it
                                # Just mark as complete
                                pass

                            # Ignore other message types (SystemMessage, etc.)

                        # Save any remaining AI response content to database
                        if ai_response_content:
                            db.add_message(conversation_id, "ai", ai_response_content)

                        # Add AI response to conversation history
                        if ai_response_content:
                            conversation_history.append({
                                "role": "assistant",
                                "content": ai_response_content
                            })

                        # Update conversation title if not already updated
                        stored_messages = db.get_messages(conversation_id)
                        human_ai_messages = [m for m in stored_messages if m['role'] in ['human', 'ai']]
                        if len(human_ai_messages) >= 2:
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
                        import traceback
                        traceback.print_exc()

        except WebSocketDisconnect:
            print(f"Client disconnected: {conversation_id}")
            if sdk_client is not None:
                await sdk_client.disconnect()
        except Exception as e:
            print(f"WebSocket error: {str(e)}")
            import traceback
            traceback.print_exc()
            if sdk_client is not None:
                await sdk_client.disconnect()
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
