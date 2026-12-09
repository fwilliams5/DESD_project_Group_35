import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

# load  the environment variables from the project root.
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE", "desd_marketplace"
)

_client = None


def get_client():
    """Return a reusable MongoDB client."""
    global _client

    if not MONGODB_URI:
        raise RuntimeError(
            "MONGODB_URI is missing from the environment."
        )

    if _client is None:
        _client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=5000
        )

    return _client


def get_database():
    """Return the marketplace database."""
    return get_client()[MONGODB_DATABASE]


def test_connection():
    """Verify connectivity to MongoDB Atlas."""
    get_client().admin.command("ping")
    return True


def close_connection():
    """Close the MongoDB connection."""
    global _client

    if _client is not None:
        _client.close()
        _client = None


if __name__ == "__main__":
    try:
        test_connection()
        print("MongoDB connection successful.")
        print(f"Connected database: {MONGODB_DATABASE}")
    finally:
        close_connection()