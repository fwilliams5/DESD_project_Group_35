import sys
from pathlib import Path

import mongomock
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import connection  # noqa: E402


@pytest.fixture(autouse=True)
def db():
    database = mongomock.MongoClient().db
    connection.set_database(database)
    import seed_db
    seed_db.main()
    yield database
    connection.set_database(None)
