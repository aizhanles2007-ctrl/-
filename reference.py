"""Анықтамалықтар: пайдаланушылар және инструктаж түрлері."""
from typing import List

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database.db import SessionDep
from app.database.models import (
    InstructionType, InstructionTypeCreate, InstructionTypeRead, User, UserRead,
)

router = APIRouter(tags=["Анықтамалықтар"])


@router.get("/users", response_model=List[UserRead])
def list_users(session: SessionDep):
    return session.exec(select(User).order_by(User.full_name)).all()


@router.get("/instruction-types", response_model=List[InstructionTypeRead])
def list_types(session: SessionDep):
    return session.exec(select(InstructionType).order_by(InstructionType.id)).all()


@router.post("/instruction-types", response_model=InstructionTypeRead, status_code=201)
def create_type(data: InstructionTypeCreate, session: SessionDep):
    exists = session.exec(select(InstructionType).where(InstructionType.name == data.name)).first()
    if exists:
        raise HTTPException(status_code=409, detail="Мұндай инструктаж түрі бар")
    item = InstructionType(**data.model_dump())
    session.add(item)
    session.commit()
    session.refresh(item)
    return item
