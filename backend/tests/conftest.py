import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Ensure root workspace is on python sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from opsdesk.backend.app.main import app
from opsdesk.backend.app.core.config import settings


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
