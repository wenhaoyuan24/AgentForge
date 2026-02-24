"""Database storage for conversation history."""

import os
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


class ConversationDatabase:
    """SQLite database for storing conversation history."""

    def __init__(self, db_path: str):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path

        # Ensure parent directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = self._connect()
        self._create_tables()

    def _connect(self) -> sqlite3.Connection:
        """Create database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()

        # Check if conversations table exists and has old schema
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='conversations'
        """)
        table_exists = cursor.fetchone() is not None

        if table_exists:
            # Check schema
            cursor.execute("PRAGMA table_info(conversations)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}

            # If old schema detected, raise error and guide to migration
            if "title" not in columns or "updated_at" not in columns:
                print("\n" + "="*60)
                print("⚠️  SCHEMA MISMATCH ERROR")
                print("="*60)
                print("\nYour database has an old schema!")
                print("Please run ONE of the following commands:\n")
                print("1. Migrate old database (preserves all data):")
                print("   ./run.sh --migrate\n")
                print("2. Start fresh (delete old database):")
                print("   rm data/conversations.db\n")
                print("="*60 + "\n")
                raise Exception(
                    "Database schema mismatch. "
                    "Run './run.sh --migrate' to upgrade existing data, "
                    "or 'rm data/conversations.db' to start fresh."
                )

        # Create conversations table (new schema)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT DEFAULT '新对话',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                prompt TEXT,
                model TEXT,
                metadata TEXT
            )
        """)

        # Create messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                message_type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        """)

        self.conn.commit()

    def create_conversation(
        self,
        prompt: str = None,
        model: str = "claude-sonnet-4.5",
        metadata: Optional[Dict[str, Any]] = None,
        conversation_id: str = None
    ) -> str:
        """
        Create a new conversation record.

        Args:
            prompt: Initial user prompt
            model: Model name used
            metadata: Additional metadata
            conversation_id: Optional specific conversation ID

        Returns:
            Conversation ID
        """
        import uuid
        cursor = self.conn.cursor()

        if conversation_id is None:
            conversation_id = str(uuid.uuid4())

        metadata_json = json.dumps(metadata) if metadata else None
        title = prompt[:30] if prompt and len(prompt) <= 30 else (prompt[:27] + "..." if prompt else "新对话")

        cursor.execute("""
            INSERT INTO conversations (id, title, prompt, model, metadata, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (conversation_id, title, prompt, model, metadata_json))

        self.conn.commit()
        return conversation_id

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        message_type: str = "text"
    ):
        """
        Add a message to a conversation.

        Args:
            conversation_id: ID of the conversation
            role: Message role (user, assistant, tool)
            content: Message content
            message_type: Type of message (text, tool_use, tool_result)
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO messages (conversation_id, role, content, message_type)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, role, content, message_type))

        # Update conversation updated_at timestamp
        cursor.execute("""
            UPDATE conversations SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (conversation_id,))

        self.conn.commit()

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """
        Get conversation details.

        Args:
            conversation_id: ID of the conversation

        Returns:
            Conversation details or None if not found
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM conversations WHERE id = ?
        """, (conversation_id,))

        row = cursor.fetchone()
        if row:
            conv = dict(row)
            # Add 'Z' suffix to timestamps to indicate UTC time
            if conv.get('created_at') and not conv['created_at'].endswith('Z'):
                conv['created_at'] = conv['created_at'] + 'Z'
            if conv.get('updated_at') and not conv['updated_at'].endswith('Z'):
                conv['updated_at'] = conv['updated_at'] + 'Z'
            return conv
        return None

    def get_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        """
        Get all messages from a conversation (alias for get_conversation_messages).

        Args:
            conversation_id: ID of the conversation

        Returns:
            List of message dictionaries
        """
        return self.get_conversation_messages(conversation_id)

    def get_conversation_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        """
        Get all messages from a conversation.

        Args:
            conversation_id: ID of the conversation

        Returns:
            List of message dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC
        """, (conversation_id,))

        return [dict(row) for row in cursor.fetchall()]

    def list_conversations(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        List recent conversations.

        Args:
            limit: Maximum number of conversations to return

        Returns:
            List of conversation dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM conversations
            ORDER BY updated_at DESC
            LIMIT ?
        """, (limit,))

        conversations = [dict(row) for row in cursor.fetchall()]

        # Add 'Z' suffix to timestamps to indicate UTC time
        for conv in conversations:
            if conv.get('created_at') and not conv['created_at'].endswith('Z'):
                conv['created_at'] = conv['created_at'] + 'Z'
            if conv.get('updated_at') and not conv['updated_at'].endswith('Z'):
                conv['updated_at'] = conv['updated_at'] + 'Z'

        return conversations

    def update_conversation_title(self, conversation_id: str, title: str):
        """
        Update conversation title.

        Args:
            conversation_id: ID of the conversation
            title: New title
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE conversations
            SET title = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (title, conversation_id))
        self.conn.commit()

    def delete_conversation(self, conversation_id: str):
        """
        Delete a conversation and all its messages.

        Args:
            conversation_id: ID of the conversation
        """
        cursor = self.conn.cursor()

        # Delete messages first
        cursor.execute("""
            DELETE FROM messages WHERE conversation_id = ?
        """, (conversation_id,))

        # Delete conversation
        cursor.execute("""
            DELETE FROM conversations WHERE id = ?
        """, (conversation_id,))

        self.conn.commit()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
