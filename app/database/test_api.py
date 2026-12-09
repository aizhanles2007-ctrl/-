
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.db import get_session


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)


@pytest.fixture(name="client")
def client_fixture():
    SQLModel.metadata.create_all(engine)

    def get_test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(engine)


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200


def test_students_endpoint(client):
    response = client.get("/students/")
    assert response.status_code in [200, 401, 403]


def test_instructions_endpoint(client):
    response = client.get("/instructions/")
    assert response.status_code in [200, 401, 403]


def test_login_invalid(client):
    response = client.post(
        "/auth/login",
        data={
            "username": "wrong_user",
            "password": "wrong_password"
        }
    )
    assert response.status_code in [400, 401, 422]


def test_invalid_endpoint(client):
    response = client.get("/wrong-endpoint")
    assert response.status_code == 404
