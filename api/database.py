"""Lazy MongoDB connection and indexes for user accounts and saved reports."""

import os
from threading import Lock
from typing import Any

from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from api.config import require_setting


_client: MongoClient[Any] | None = None
_database: Database[Any] | None = None
_database_lock = Lock()


# Open MongoDB only when a user feature needs it, then reuse the connection.
def get_db() -> Database[Any]:
    """Connect only when an account feature is used, then prepare its indexes."""
    global _client, _database
    if _database is not None:
        return _database

    with _database_lock:
        if _database is not None:
            return _database

        uri = require_setting("MONGODB_URI")
        database_name = os.getenv("MONGODB_DB") or "oralguard"

        try:
            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            client.admin.command("ping")
            database = client[database_name]
            database["users"].create_index(
                [("email", ASCENDING)],
                unique=True,
                name="users_email_unique",
            )
            database["assessments"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="assessments_user_created_at",
            )
        except Exception:
            if "client" in locals():
                client.close()
            raise HTTPException(
                status_code=503,
                detail="Account services are unavailable. Check MongoDB Atlas configuration and connectivity.",
            ) from None

        _client = client
        _database = database
        return database
