import logging

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User

from .conftest import PASSWORD


def test_register_success(client):
    r = client.post("/api/register", json={"login": "alice", "password": PASSWORD})
    assert r.status_code == 201
    assert r.json() == {"message": "user создан"}

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.login == "alice"))
    assert user is not None
    assert user.password_hash != PASSWORD
    assert user.password_hash.startswith("$argon2id$")  # пароль хранится только как хэш


def test_register_duplicate_login(client):
    body = {"login": "alice", "password": PASSWORD}
    assert client.post("/api/register", json=body).status_code == 201
    r = client.post("/api/register", json=body)
    assert r.status_code == 409
    assert "занят" in r.json()["message"]


def test_register_weak_password(client):
    r = client.post("/api/register", json={"login": "alice", "password": "weak"})
    assert r.status_code == 422
    assert "password" in r.json()["message"]


def test_register_invalid_login(client):
    r = client.post("/api/register", json={"login": "a b", "password": PASSWORD})
    assert r.status_code == 422
    r = client.post("/api/register", json={"login": "ab", "password": PASSWORD})
    assert r.status_code == 422


def test_same_password_gives_different_hashes(client):
    client.post("/api/register", json={"login": "alice", "password": PASSWORD})
    client.post("/api/register", json={"login": "bobby", "password": PASSWORD})
    with SessionLocal() as db:
        hashes = db.scalars(select(User.password_hash)).all()
    assert len(set(hashes)) == 2  # у каждого пароля своя соль


def test_password_never_logged(client, caplog):
    caplog.set_level(logging.INFO)
    client.post("/api/register", json={"login": "alice", "password": PASSWORD})
    client.post("/api/register", json={"login": "alice", "password": PASSWORD})  # дубль
    client.post("/api/register", json={"login": "bobby", "password": "Weak1pass"})  # ошибка валидации
    events = [r.getMessage() for r in caplog.records]
    assert {"user_registered", "register_duplicate_login", "validation_failed"} <= set(events)
    assert PASSWORD not in caplog.text and "Weak1pass" not in caplog.text
