import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import LoginIn, RegisterIn
from ..security import create_access_token, hash_password, verify_dummy, verify_password

router = APIRouter(prefix="/api", tags=["auth"])
logger = logging.getLogger("app.auth")


@router.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.login == data.login)) is not None:
        logger.error("register_duplicate_login", extra={"login": data.login})
        raise HTTPException(409, "Этот логин уже занят")

    user = User(login=data.login, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # гонка: логин заняли между проверкой и вставкой
        db.rollback()
        logger.error("register_duplicate_login", extra={"login": data.login})
        raise HTTPException(409, "Этот логин уже занят")

    logger.info("user_registered", extra={"user_id": user.id, "login": user.login})
    return {"message": "user создан"}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.login == data.login))
    if user is None:
        verify_dummy(data.password)
    if user is None or not verify_password(data.password, user.password_hash):
        logger.error("login_failed", extra={"login": data.login[:32]})
        raise HTTPException(401, "Неверный логин или пароль")
    logger.info("login_ok", extra={"user_id": user.id})
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "login": user.login}
