import os
import tempfile

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

from app.main import app  # noqa: E402
from app.db.database import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_token(client):
    client.post("/auth/register", json={
        "name": "Admin", "email": "admin@test.dev", "password": "Adminpass1", "role": "admin",
    })
    # role is forced to "member" by the endpoint, so bootstrap an admin directly via DB
    from app.db.database import SessionLocal
    from app.models.user import User, Role
    db = SessionLocal()
    user = db.query(User).filter(User.email == "admin@test.dev").first()
    user.role = Role.admin
    db.commit()
    db.close()

    resp = client.post("/auth/login", json={"email": "admin@test.dev", "password": "Adminpass1"})
    return resp.json()["access_token"]


@pytest.fixture
def member_token(client):
    client.post("/auth/register", json={
        "name": "Member One", "email": "member@test.dev", "password": "Memberpass1",
    })
    resp = client.post("/auth/login", json={"email": "member@test.dev", "password": "Memberpass1"})
    token = resp.json()["access_token"]
    client.put("/tenant-profile/me", json={
        "full_name": "Member One",
        "age": 25,
        "origin_city": "Bengaluru",
        "purpose_of_stay": "Work",
    }, headers={"Authorization": f"Bearer {token}"})
    return token


@pytest.fixture
def staff_token(client, admin_token):
    client.post(
        "/auth/admin/create-staff",
        json={"name": "Staffer", "email": "staffer@test.dev", "password": "staffpass", "role": "staff"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    resp = client.post("/auth/login", json={"email": "staffer@test.dev", "password": "staffpass"})
    return resp.json()["access_token"]
