"""Database management for deepagent."""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import os


class ConversationDB:
    """Conversation history database manager."""

    def __init__(self, db_path: str = None):
        """Initialize database.

        Args:
            db_path: Path to SQLite database file. If None, uses default path.
        """
        if db_path is None:
            # Default: data/conversations.db relative to project root
            script_dir = Path(__file__).parent.parent.parent.parent
            db_path = script_dir / "data" / "conversations.db"

        self.db_path = str(db_path)
        # Ensure parent directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')

        # Create messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations (id)
            )
        ''')

        conn.commit()
        conn.close()

    def create_conversation(self, conversation_id: str, title: str = "新对话") -> Dict:
        """Create a new conversation.

        Args:
            conversation_id: Unique conversation identifier
            title: Conversation title

        Returns:
            Dictionary with conversation details
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute(
            'INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)',
            (conversation_id, title, now, now)
        )

        conn.commit()
        conn.close()

        return {
            'id': conversation_id,
            'title': title,
            'created_at': now,
            'updated_at': now
        }

    def get_conversation(self, conversation_id: str) -> Optional[Dict]:
        """Get conversation details.

        Args:
            conversation_id: Conversation identifier

        Returns:
            Dictionary with conversation details, or None if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?',
            (conversation_id,)
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'title': row[1],
                'created_at': row[2],
                'updated_at': row[3]
            }
        return None

    def list_conversations(self, limit: int = 50) -> List[Dict]:
        """List all conversations (sorted by update time, descending).

        Args:
            limit: Maximum number of conversations to return

        Returns:
            List of conversation dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT ?',
            (limit,)
        )
        rows = cursor.fetchall()
        conn.close()

        return [
            {
                'id': row[0],
                'title': row[1],
                'created_at': row[2],
                'updated_at': row[3]
            }
            for row in rows
        ]

    def update_conversation_title(self, conversation_id: str, title: str):
        """Update conversation title.

        Args:
            conversation_id: Conversation identifier
            title: New title
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute(
            'UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?',
            (title, now, conversation_id)
        )

        conn.commit()
        conn.close()

    def delete_conversation(self, conversation_id: str):
        """Delete conversation and all its messages.

        Args:
            conversation_id: Conversation identifier
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
        cursor.execute('DELETE FROM conversations WHERE id = ?', (conversation_id,))

        conn.commit()
        conn.close()

    def add_message(self, conversation_id: str, role: str, content: str) -> Dict:
        """Add message to conversation.

        Args:
            conversation_id: Conversation identifier
            role: Message role (e.g., 'user', 'assistant', 'system')
            content: Message content

        Returns:
            Dictionary with message details
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        now = datetime.now().isoformat()

        # Insert message
        cursor.execute(
            'INSERT INTO messages (conversation_id, role, content, timestamp) VALUES (?, ?, ?, ?)',
            (conversation_id, role, content, now)
        )

        # Update conversation's updated_at
        cursor.execute(
            'UPDATE conversations SET updated_at = ? WHERE id = ?',
            (now, conversation_id)
        )

        message_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return {
            'id': message_id,
            'conversation_id': conversation_id,
            'role': role,
            'content': content,
            'timestamp': now
        }

    def get_messages(self, conversation_id: str) -> List[Dict]:
        """Get all messages in a conversation.

        Args:
            conversation_id: Conversation identifier

        Returns:
            List of message dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT id, role, content, timestamp FROM messages WHERE conversation_id = ? ORDER BY timestamp ASC',
            (conversation_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        return [
            {
                'id': row[0],
                'role': row[1],
                'content': row[2],
                'timestamp': row[3]
            }
            for row in rows
        ]

    def clear_messages(self, conversation_id: str):
        """Clear all messages in a conversation.

        Args:
            conversation_id: Conversation identifier
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))

        conn.commit()
        conn.close()

    def get_conversation_count(self) -> int:
        """Get total number of conversations.

        Returns:
            Number of conversations
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM conversations')
        count = cursor.fetchone()[0]

        conn.close()
        return count
