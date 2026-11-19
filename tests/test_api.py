"""Автоматты тесттер: pytest + TestClient (нақты сервер қосу қажет емес)."""
import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

from app.database import models
from app.database.db import get_session, make_engine
from app.main import app
from app.security import hash_password
from app.utils import current_semester, semester_of

TODAY = dt.date.today().isoformat()


@pytest.fixture(name="session")
def session_fixture():
    """Әр тест үшін жаңа, бос (жадтағы) база."""
    engine = make_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([
            models.User(full_name="Тест Меңгеруші", username="boss",
                        password_hash=hash_password("secret123"), role="manager"),
            models.InstructionType(name="Кіріспе нұсқау", description="Тест"),
            models.Student(full_name="Асқаров Ернар", student_code="T001", group_name="ИС-21"),
            models.Student(full_name="Бекова Дана", student_code="T002", group_name="ИС-22"),
        ])
        session.commit()
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    def override():
        yield session
    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def new_instruction(client, student_id=1, **extra):
    body = {"student_id": student_id, "type_id": 1, "responsible_id": 1, "held_on": TODAY}
    body.update(extra)
    return client.post("/instructions", json=body)


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_get_students_returns_list(client):
    r = client.get("/students")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert len(r.json()) == 2


def test_create_student_201(client):
    r = client.post("/students", json={"full_name": "Жаңа Студент", "student_code": "T003", "group_name": "ИС-23"})
    assert r.status_code == 201
    assert r.json()["id"] is not None


def test_create_student_blank_name_422(client):
    r = client.post("/students", json={"full_name": "", "student_code": "T009", "group_name": "ИС-23"})
    assert r.status_code == 422


def test_create_student_duplicate_code_409(client):
    r = client.post("/students", json={"full_name": "Қайталама", "student_code": "T001", "group_name": "ИС-21"})
    assert r.status_code == 409


def test_get_student_404(client):
    assert client.get("/students/999").status_code == 404


def test_create_instruction_201(client):
    r = new_instruction(client)
    assert r.status_code == 201
    data = r.json()
    assert data["student_name"] == "Асқаров Ернар"
    assert data["semester"] == current_semester()


def test_create_instruction_future_date_422(client):
    future = (dt.date.today() + dt.timedelta(days=5)).isoformat()
    assert new_instruction(client, held_on=future).status_code == 422


def test_search_filter(client):
    new_instruction(client, student_id=1)
    new_instruction(client, student_id=2)
    r = client.get("/instructions", params={"search": "асқар"})  # кіші әріппен іздеу
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["student_name"] == "Асқаров Ернар"


def test_patch_instruction_changes_only_sent_fields(client):
    created = new_instruction(client, note="Бастапқы").json()
    r = client.patch(f"/instructions/{created['id']}", json={"passed": False})
    assert r.status_code == 200
    assert r.json()["passed"] is False
    assert r.json()["note"] == "Бастапқы"  # өзгермеген өріс сақталды


def test_delete_instruction_then_patch_404(client):
    created = new_instruction(client).json()
    assert client.delete(f"/instructions/{created['id']}").status_code == 200
    assert client.patch(f"/instructions/{created['id']}", json={"passed": False}).status_code == 404


def test_access_allowed_and_denied(client):
    new_instruction(client, student_id=1)
    assert client.get("/students/1/access").json()["allowed"] is True
    denied = client.get("/students/2/access").json()
    assert denied["allowed"] is False
    assert denied["message"] == "Рұқсат жоқ"


def test_access_denied_if_not_passed(client):
    new_instruction(client, student_id=1, passed=False)
    assert client.get("/students/1/access").json()["allowed"] is False


def test_login(client):
    ok = client.post("/auth/login", json={"username": "boss", "password": "secret123"})
    assert ok.status_code == 200
    assert ok.json()["role"] == "manager"
    bad = client.post("/auth/login", json={"username": "boss", "password": "wrong"})
    assert bad.status_code == 401


def test_semester_of():
    assert semester_of(dt.date(2026, 11, 19)) == "2026-2027 күз"
    assert semester_of(dt.date(2027, 1, 15)) == "2026-2027 күз"
    assert semester_of(dt.date(2027, 3, 10)) == "2026-2027 көктем"
