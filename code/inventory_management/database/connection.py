"""MongoDB connection (one shared MongoClient per process)."""
import os
from functools import lru_cache

from pymongo import MongoClient

_override = None  # tests inject a mongomock database here


def _env(*names, default=None):
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


@lru_cache(maxsize=1)
def _client():
    uri = _env("MONGODB_URI", "MONGO_URI", "MONGODB_URL", default="mongodb://localhost:27017")
    timeout = int(_env("MONGODB_TIMEOUT_MS", default="8000"))
    return MongoClient(uri, serverSelectionTimeoutMS=timeout)


def get_database():
    if _override is not None:
        return _override
    name = _env("MONGODB_DB", "MONGODB_DATABASE", "MONGO_DB", "DB_NAME", default="inventory_camunda")
    return _client()[name]


def set_database(db):
    """Test hook: use a different (e.g. mongomock) database."""
    global _override
    _override = db
