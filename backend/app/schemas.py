import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

LOGIN_CHARS = re.compile(r"[A-Za-z0-9._-]+")


class RegisterIn(BaseModel):
    login: str
    password: str

    @field_validator("login")
    @classmethod
    def validate_login(cls, v: str) -> str:
        if not 3 <= len(v) <= 32:
            raise ValueError("login должен содержать от 3 до 32 символов")
        if not LOGIN_CHARS.fullmatch(v):
            raise ValueError(
                "login может содержать только латинские буквы, цифры, точку, нижнее подчёркивание и дефис"
            )
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) > 128:
            raise ValueError("password не должен быть длиннее 128 символов")
        missing = []
        if len(v) < 8:
            missing.append("минимум 8 символов")
        if not any(c.isupper() for c in v):
            missing.append("заглавная буква")
        if not any(c.islower() for c in v):
            missing.append("строчная буква")
        if not any("0" <= c <= "9" for c in v):
            missing.append("цифра")
        if not any(not c.isalnum() and not c.isspace() for c in v):
            missing.append("специальный символ")
        if missing:
            raise ValueError("password слишком слабый, не хватает: " + ", ".join(missing))
        return v


class LoginIn(BaseModel):
    login: str
    password: str


class ResourceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=10000)


class ResourceUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    content: Optional[str] = Field(default=None, max_length=10000)


class PermissionIn(BaseModel):
    login: str = Field(min_length=1, max_length=32)
    can_read: bool = False
    can_update: bool = False
    can_delete: bool = False
