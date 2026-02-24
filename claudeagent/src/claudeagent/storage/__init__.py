"""Storage module for conversation history."""

__all__ = ["ConversationDatabase"]


def __getattr__(name: str):
    """Lazy load modules."""
    if name == "ConversationDatabase":
        from .database import ConversationDatabase
        return ConversationDatabase
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

