"""Хэширование паролей (Argon2id / bcrypt) и токены доступа (JWT)."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError

from .config import settings

# Соль генерируется автоматически для каждого пароля и хранится внутри хэша.
_argon2 = PasswordHasher(
    time_cost=settings.argon2_time_cost,
    memory_cost=settings.argon2_memory_cost,
    parallelism=settings.argon2_parallelism,
    type=Type.ID,
)


def hash_password(password: str) -> str:
    if settings.hash_scheme == "bcrypt":
        raw = password.encode("utf-8")[:72]  # ограничение bcrypt
        return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=settings.bcrypt_rounds)).decode("ascii")
    return _argon2.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Схему определяем по самому хэшу, поэтому смена HASH_SCHEME не ломает старых пользователей."""
    try:
        if password_hash.startswith("$argon2"):
            return _argon2.verify(password_hash, password)
        if password_hash.startswith("$2"):
            return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("ascii"))
    except (VerificationError, InvalidHashError, ValueError):
        return False
    return False


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return hash_password("dummy-Password-1!")


def verify_dummy(password: str) -> None:
    """Выравнивает время ответа, когда логин не найден (защита от перебора логинов по времени)."""
    verify_password(password, _dummy_hash())


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.token_ttl_minutes)}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
