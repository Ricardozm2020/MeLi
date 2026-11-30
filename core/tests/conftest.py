import pytest
from fastapi.testclient import TestClient

from meli.app import create_app
from meli.config import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path, storage="sqlite")


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))
