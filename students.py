"""Студенттер: CRUD, іздеу және қолжетімділікті тексеру."""
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from sqlalchemy import String, func
from sqlmodel import select

from app.database.db import SessionDep
from app.database.models import (
    AccessResult, Student, StudentCreate, StudentRead, StudentUpdate,
)
from app.services.safety_checker import check_access

router = APIRouter(prefix="/students", tags=["Студенттер"])


def _get_or_404(session, student_id: int) -> Student:
    student = session.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Студент табылмады")
    return student


@router.get("", response_model=List[StudentRead])
def list_students(session: SessionDep, search: Optional[str] = None, group: Optional[str] = None):
    """Студенттер тізімі. search — аты-жөні бөлігі, group — топ."""
    stmt = select(Student)
    if search:
        # lower_kz — кирилл әріптерін кішірейтетін функция (db.py-да тіркелген)
        stmt = stmt.where(
            func.lower_kz(Student.full_name, type_=String).contains(search.lower(), autoescape=True)
        )
    if group:
        stmt = stmt.where(Student.group_name == group)
    return session.exec(stmt.order_by(Student.full_name)).all()


@router.get("/{student_id}", response_model=StudentRead)
def get_student(student_id: int, session: SessionDep):
    return _get_or_404(session, student_id)


@router.post("", response_model=StudentRead, status_code=201)
def create_student(data: StudentCreate, session: SessionDep):
    if session.exec(select(Student).where(Student.student_code == data.student_code)).first():
        raise HTTPException(status_code=409, detail="Мұндай студенттік код бұрыннан бар")
    student = Student(**data.model_dump())
    session.add(student)
    session.commit()
    session.refresh(student)
    return student


@router.patch("/{student_id}", response_model=StudentRead)
def update_student(student_id: int, data: StudentUpdate, session: SessionDep):
    student = _get_or_404(session, student_id)
    update_data = data.model_dump(exclude_unset=True)  # тек жіберілген өрістер
    new_code = update_data.get("student_code")
    if new_code and new_code != student.student_code:
        if session.exec(select(Student).where(Student.student_code == new_code)).first():
            raise HTTPException(status_code=409, detail="Мұндай студенттік код бұрыннан бар")
    student.sqlmodel_update(update_data)
    session.add(student)
    session.commit()
    session.refresh(student)
    return student


@router.delete("/{student_id}")
def delete_student(student_id: int, session: SessionDep):
    student = _get_or_404(session, student_id)
    session.delete(student)  # cascade арқылы оның инструктаждары да жойылады
    session.commit()
    return {"detail": "Студент және оның инструктаж жазбалары жойылды"}


@router.get("/{student_id}/access", response_model=AccessResult)
def student_access(student_id: int, session: SessionDep, semester: Optional[str] = None):
    """Студентке жабдыққа рұқсат бар ма? (ағымдағы семестр бойынша)"""
    student = _get_or_404(session, student_id)
    return check_access(session, student, semester)
