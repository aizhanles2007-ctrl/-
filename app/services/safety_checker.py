"""Safety Checker: студент ағымдағы семестрде инструктаждан өтті ме?

Бұл Business Logic Layer-дің негізгі бөлігі. Router тек осы функцияны шақырады.
"""
from typing import Optional

from sqlmodel import Session, col, select

from app.database.models import AccessResult, Instruction, Student
from app.utils import current_semester


def check_access(session: Session, student: Student, semester: Optional[str] = None) -> AccessResult:
    semester = semester or current_semester()

    # Осы семестрде "өтті" деп белгіленген ең соңғы инструктажды іздейміз
    stmt = (
        select(Instruction)
        .where(
            Instruction.student_id == student.id,
            Instruction.semester == semester,
            col(Instruction.passed).is_(True),
        )
        .order_by(col(Instruction.held_on).desc())
    )
    last = session.exec(stmt).first()

    allowed = last is not None
    return AccessResult(
        student_id=student.id,
        student_name=student.full_name,
        group_name=student.group_name,
        semester=semester,
        allowed=allowed,
        message="Рұқсат берілді" if allowed else "Рұқсат жоқ",
        last_instruction_date=last.held_on if last else None,
        instruction_type=last.instruction_type.name if last and last.instruction_type else None,
    )
