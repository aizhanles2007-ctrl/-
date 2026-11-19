"""ORM-модельдер (кестелер) және Pydantic-схемалар (кіріс/шығыс деректер)."""
import datetime as dt
from typing import List, Optional

from pydantic import field_validator
from sqlmodel import Field, Relationship, SQLModel


# ====================================================================
# 1. КЕСТЕЛЕР (table=True) — деректер базасындағы нақты кестелер
# ====================================================================
class User(SQLModel, table=True):
    """Жүйе пайдаланушысы: зертхана меңгерушісі немесе оқытушы."""
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    full_name: str
    username: str = Field(index=True, unique=True)
    password_hash: str
    role: str = Field(default="teacher")  # "manager" немесе "teacher"

    # Байланыс: бір пайдаланушы көп инструктаж жазбасына жауапты
    instructions: List["Instruction"] = Relationship(back_populates="responsible")


class Student(SQLModel, table=True):
    """Студент."""
    id: Optional[int] = Field(default=None, primary_key=True)
    full_name: str = Field(index=True)
    student_code: str = Field(unique=True)
    group_name: str = Field(index=True)

    # Студент жойылса, оның инструктаж жазбалары да жойылады (cascade)
    instructions: List["Instruction"] = Relationship(
        back_populates="student",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class InstructionType(SQLModel, table=True):
    """Инструктаж түрі (кіріспе, қайталама, жоспардан тыс...)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    description: Optional[str] = None

    instructions: List["Instruction"] = Relationship(back_populates="instruction_type")


class Instruction(SQLModel, table=True):
    """Журнал жазбасы: қай студент, қандай инструктаж, қашан, кім өткізді."""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id", index=True)
    type_id: int = Field(foreign_key="instructiontype.id")
    responsible_id: int = Field(foreign_key="users.id")
    held_on: dt.date                      # инструктаж өткен күн
    semester: str = Field(index=True)     # мысалы: "2026-2027 күз"
    passed: bool = Field(default=True)    # инструктаждан өтті ме?
    note: Optional[str] = None            # ескерту

    student: Optional[Student] = Relationship(back_populates="instructions")
    instruction_type: Optional[InstructionType] = Relationship(back_populates="instructions")
    responsible: Optional[User] = Relationship(back_populates="instructions")


# ====================================================================
# 2. СХЕМАЛАР — API арқылы келетін/қайтатын деректер (кесте емес)
# ====================================================================
def _not_blank(value: Optional[str]) -> Optional[str]:
    """Бос жолдарды (тек бос орындар) қабылдамау."""
    if value is None:
        return value
    value = value.strip()
    if not value:
        raise ValueError("Өріс бос болмауы керек")
    return value


# ---------- Студенттер ----------
class StudentCreate(SQLModel):
    full_name: str = Field(min_length=2, max_length=100)
    student_code: str = Field(min_length=3, max_length=20)
    group_name: str = Field(min_length=2, max_length=20)

    @field_validator("full_name", "student_code", "group_name")
    @classmethod
    def check_not_blank(cls, v):
        return _not_blank(v)


class StudentUpdate(SQLModel):
    """PATCH үшін: барлық өріс міндетті емес."""
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    student_code: Optional[str] = Field(default=None, min_length=3, max_length=20)
    group_name: Optional[str] = Field(default=None, min_length=2, max_length=20)

    @field_validator("full_name", "student_code", "group_name")
    @classmethod
    def check_not_blank(cls, v):
        return _not_blank(v)


class StudentRead(SQLModel):
    id: int
    full_name: str
    student_code: str
    group_name: str


# ---------- Инструктаж түрлері және пайдаланушылар ----------
class InstructionTypeCreate(SQLModel):
    name: str = Field(min_length=3, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)

    @field_validator("name")
    @classmethod
    def check_not_blank(cls, v):
        return _not_blank(v)


class InstructionTypeRead(SQLModel):
    id: int
    name: str
    description: Optional[str] = None


class UserRead(SQLModel):
    id: int
    full_name: str
    username: str
    role: str


class LoginRequest(SQLModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


# ---------- Инструктаж журналы ----------
class InstructionCreate(SQLModel):
    student_id: int
    type_id: int
    responsible_id: int
    held_on: dt.date
    passed: bool = True
    note: Optional[str] = Field(default=None, max_length=300)

    @field_validator("held_on")
    @classmethod
    def date_not_in_future(cls, v):
        if v > dt.date.today():
            raise ValueError("Инструктаж күні болашақта болмауы керек")
        return v


class InstructionUpdate(SQLModel):
    """PATCH үшін: тек өзгерткісі келген өрістер жіберіледі."""
    type_id: Optional[int] = None
    responsible_id: Optional[int] = None
    held_on: Optional[dt.date] = None
    passed: Optional[bool] = None
    note: Optional[str] = Field(default=None, max_length=300)

    @field_validator("held_on")
    @classmethod
    def date_not_in_future(cls, v):
        if v is not None and v > dt.date.today():
            raise ValueError("Инструктаж күні болашақта болмауы керек")
        return v


class InstructionRead(SQLModel):
    """Журнал жолы: идентификаторлармен қатар аттары да қайтарылады."""
    id: int
    student_id: int
    student_name: str
    group_name: str
    type_id: int
    type_name: str
    responsible_id: int
    responsible_name: str
    held_on: dt.date
    semester: str
    passed: bool
    note: Optional[str] = None


class AccessResult(SQLModel):
    """Қолжетімділікті тексеру нәтижесі (Safety Checker жауабы)."""
    student_id: int
    student_name: str
    group_name: str
    semester: str
    allowed: bool
    message: str
    last_instruction_date: Optional[dt.date] = None
    instruction_type: Optional[str] = None
