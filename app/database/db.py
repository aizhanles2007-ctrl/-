"""Мәліметтер базасына қосылу (Database Layer-ге қолжетімділік)."""
import os
from typing import Annotated

from fastapi import Depends
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.database import models  # noqa: F401  (кестелер тіркелуі үшін)

# Мекенжай ортаның айнымалысынан алынады, болмаса жергілікті database.db қолданылады
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///database.db")
# echo=True болса, консольде SQL-командалар (CREATE TABLE, INSERT) көрінеді
SQL_ECHO = os.getenv("SQL_ECHO", "true").lower() == "true"


def _lower_kz(value):
    """SQLite кирилл әріптерін кішірейте алмайды, сондықтан Python функциясын береміз."""
    return value.lower() if isinstance(value, str) else value


def make_engine(url: str, echo: bool = False):
    """Engine жасайды. SQLite үшін қосымша баптаулар қосылады."""
    kwargs = {"echo": echo}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool  # тест үшін жадтағы база

    engine = create_engine(url, **kwargs)

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _on_connect(dbapi_connection, _record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")  # сыртқы кілттерді тексеруді қосу
            cursor.close()
            dbapi_connection.create_function("lower_kz", 1, _lower_kz)

    return engine


engine = make_engine(DATABASE_URL, echo=SQL_ECHO)


def init_db() -> None:
    """Барлық кестелерді (егер жоқ болса) жасайды."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """Әр сұраныс үшін сессия ашады, жұмыс біткен соң жабады (Depends үшін)."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
