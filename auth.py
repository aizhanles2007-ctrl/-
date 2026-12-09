"""Жүйеге кіру (аутентификация)."""
from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database.db import SessionDep
from app.database.models import LoginRequest, User, UserRead
from app.security import verify_password

router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post("/login", response_model=UserRead)
def login(data: LoginRequest, session: SessionDep):
    user = session.exec(select(User).where(User.username == data.username)).first()
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Логин немесе пароль қате")
    return user
