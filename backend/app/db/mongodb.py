"""MongoDB connection management."""

from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import settings

_client: Optional[MongoClient] = None


def connect_to_mongo() -> None:
    """Initialize the MongoDB client using environment configuration."""
    global _client
    if _client is None:
        _client = MongoClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        )


def close_mongo_connection() -> None:
    """Close the MongoDB client connection on application shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_database() -> Database:
    """Return the configured MongoDB database instance."""
    if _client is None:
        connect_to_mongo()
    assert _client is not None
    return _client[settings.mongodb_db_name]


def check_mongo_health() -> dict[str, str]:
    """Ping MongoDB to report connectivity status without blocking startup."""
    try:
        db = get_database()
        db.command("ping")
        return {"status": "connected", "database": settings.mongodb_db_name}
    except PyMongoError as exc:
        return {"status": "disconnected", "detail": str(exc)}
