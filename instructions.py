"""Инструктаж журналы: толық CRUD және сүзгілер."""
import datetime as dt
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from sqlalchemy import String, func
from sqlmodel import col, select

from app.database.db import SessionDep
from app.database.models import (
    Instruction, InstructionCreate, InstructionRead, InstructionType,
    InstructionUpdate, Student, User,
)
from app.utils import semester_of

router = APIRouter(prefix="/instructions", tags=["Инструктаж журналы"])


def to_read(item: Instruction) -> InstructionRead:
    """Кесте жолын журналда көрсетуге ыңғайлы түрге айналдырады."""
    return InstructionRead(
        id=item.id,
        student_id=item.student_id,
        student_name=item.student.full_name,
        group_name=item.student.group_name,
        type_id=item.type_id,
        type_name=item.instruction_type.name,
        responsible_id=item.responsible_id,
        responsible_name=item.responsible.full_name,
        held_on=item.held_on,
        semester=item.semester,
        passed=item.passed,
        note=item.note,
    )


def _get_or_404(session, instruction_id: int) -> Instruction:
    item = session.get(Instruction, instruction_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Журнал жазбасы табылмады")
    return item


def _check_refs(session, student_id=None, type_id=None, responsible_id=None):
    """Сілтеме жасалған студент, түр, пайдаланушы бар екенін тексереді."""
    if student_id is not None and session.get(Student, student_id) is None:
        raise HTTPException(status_code=404, detail="Студент табылмады")
    if type_id is not None and session.get(InstructionType, type_id) is None:
        raise HTTPException(status_code=404, detail="Инструктаж түрі табылмады")
    if responsible_id is not None and session.get(User, responsible_id) is None:
        raise HTTPException(status_code=404, detail="Жауапты адам табылмады")


@router.get("", response_model=List[InstructionRead])
def list_instructions(
    session: SessionDep,
    search: Optional[str] = None,        # студент аты-жөні бөлігі
    group: Optional[str] = None,
    type_id: Optional[int] = None,
    semester: Optional[str] = None,
    passed: Optional[bool] = None,
    date_from: Optional[dt.date] = None,  # күн аралығы (min/max баға аналогы)
    date_to: Optional[dt.date] = None,
):
    stmt = select(Instruction).join(Student)
    if search:
        stmt = stmt.where(
            func.lower_kz(Student.full_name, type_=String).contains(search.lower(), autoescape=True)
        )
    if group:
        stmt = stmt.where(Student.group_name == group)
    if type_id is not None:
        stmt = stmt.where(Instruction.type_id == type_id)
    if semester:
        stmt = stmt.where(Instruction.semester == semester)
    if passed is not None:
        stmt = stmt.where(Instruction.passed == passed)
    if date_from:
        stmt = stmt.where(Instruction.held_on >= date_from)
    if date_to:
        stmt = stmt.where(Instruction.held_on <= date_to)
    stmt = stmt.order_by(col(Instruction.held_on).desc(), col(Instruction.id).desc())
    return [to_read(i) for i in session.exec(stmt).all()]


@router.get("/{instruction_id}", response_model=InstructionRead)
def get_instruction(instruction_id: int, session: SessionDep):
    return to_read(_get_or_404(session, instruction_id))


@router.post("", response_model=InstructionRead, status_code=201)
def create_instruction(data: InstructionCreate, session: SessionDep):
    _check_refs(session, data.student_id, data.type_id, data.responsible_id)
    item = Instruction(**data.model_dump(), semester=semester_of(data.held_on))
    session.add(item)
    session.commit()
    session.refresh(item)
    return to_read(item)


@router.patch("/{instruction_id}", response_model=InstructionRead)
def update_instruction(instruction_id: int, data: InstructionUpdate, session: SessionDep):
    item = _get_or_404(session, instruction_id)
    update_data = data.model_dump(exclude_unset=True)
    _check_refs(session, None, update_data.get("type_id"), update_data.get("responsible_id"))
    item.sqlmodel_update(update_data)
    if "held_on" in update_data and item.held_on:
        item.semester = semester_of(item.held_on)  # күн өзгерсе, семестр де өзгереді
    session.add(item)
    session.commit()
    session.refresh(item)
    return to_read(item)


@router.delete("/{instruction_id}")
def delete_instruction(instruction_id: int, session: SessionDep):
    item = _get_or_404(session, instruction_id)
    session.delete(item)
    session.commit()
    return {"detail": "Журнал жазбасы жойылды"}
