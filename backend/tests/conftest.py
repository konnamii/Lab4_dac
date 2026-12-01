import os

# Тесты идут на SQLite в памяти и с лёгкими параметрами Argon2 — до импорта приложения.
os.environ.update(
    {
        "DATABASE_URL": "sqlite://",
        "APP_ENV": "test",
        "SECRET_KEY": "test-secret-key-for-pytest-0123456789",
        "HASH_SCHEME": "argon2id",
        "ARGON2_TIME_COST": "1",
        "ARGON2_MEMORY_COST": "1024",
        "ARGON2_PARALLELISM": "1",
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "Str0ng!Pass"


@pytest.fixture(autouse=True)
def _clean_db():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_user(client):
    """Регистрирует пользователя, логинит его и возвращает заголовок Authorization."""

    def _make(login: str) -> dict:
        r = client.post("/api/register", json={"login": login, "password": PASSWORD})
        assert r.status_code == 201, r.text
        r = client.post("/api/login", json={"login": login, "password": PASSWORD})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _make
