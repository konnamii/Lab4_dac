"""Конфигурация приложения: все параметры берутся из переменных окружения (.env)."""
import os
from dataclasses import dataclass

_DEV_SECRET = "dev-only-secret-change-me-0123456789"


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg2://app:app_password@db:5432/app")
    hash_scheme: str = os.getenv("HASH_SCHEME", "argon2id").lower()  # argon2id | bcrypt
    secret_key: str = os.getenv("SECRET_KEY", _DEV_SECRET)
    app_env: str = os.getenv("APP_ENV", "development")
    port: int = _int("PORT", 8000)
    # параметры Argon2id
    argon2_time_cost: int = _int("ARGON2_TIME_COST", 3)
    argon2_memory_cost: int = _int("ARGON2_MEMORY_COST", 65536)  # КиБ
    argon2_parallelism: int = _int("ARGON2_PARALLELISM", 4)
    # параметры bcrypt
    bcrypt_rounds: int = _int("BCRYPT_ROUNDS", 12)
    # срок жизни токена доступа
    token_ttl_minutes: int = _int("TOKEN_TTL_MINUTES", 60)


settings = Settings()

if settings.hash_scheme not in {"argon2id", "bcrypt"}:
    raise RuntimeError("HASH_SCHEME должен быть 'argon2id' или 'bcrypt'")
if settings.app_env == "production" and settings.secret_key == _DEV_SECRET:
    raise RuntimeError("В production нужно задать собственный SECRET_KEY")
