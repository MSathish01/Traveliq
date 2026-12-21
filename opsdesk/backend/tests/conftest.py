import os
import sys
from pathlib import Path
import pytest
import httpx

# Compatibility patch for starlette 0.35.1 TestClient with httpx >= 0.28.0
_orig_httpx_init = httpx.Client.__init__
def _compat_httpx_init(self, *args, **kwargs):
    kwargs.pop("app", None)
    return _orig_httpx_init(self, *args, **kwargs)
httpx.Client.__init__ = _compat_httpx_init

from fastapi.testclient import TestClient

# Ensure root workspace is on python sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from opsdesk.backend.app.main import app
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.database import Base, engine, ensure_sqlite_schema


@pytest.fixture(scope="session", autouse=True)
def initialize_test_database():
    """Ensure SQLAlchemy tables and SQLite schema exist before tests that use SessionLocal directly."""
    Base.metadata.create_all(bind=engine)
    if "sqlite" in settings.DATABASE_URL:
        ensure_sqlite_schema()
    yield


@pytest.fixture(scope="function")
def client():
    with TestClient(app) as test_client:
        yield test_client
