def test_register_forces_member_role(client):
    resp = client.post("/auth/register", json={
        "name": "Sneaky", "email": "sneaky@test.dev", "password": "Pass1234", "role": "admin", "unit_number": "claimed-unit",
    })
    assert resp.status_code == 201
    assert resp.json()["role"] == "member"  # role from payload must be ignored
    assert resp.json()["unit_number"] is None
    from app.db.database import SessionLocal
    from app.models.user import User
    with SessionLocal() as db:
        assert db.query(User).filter(User.email == "sneaky@test.dev").one().organization_id is None


def test_duplicate_email_rejected(client):
    payload = {"name": "A", "email": "dup@test.dev", "password": "Pass1234"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 400


def test_login_wrong_password(client):
    client.post("/auth/register", json={"name": "A", "email": "a@test.dev", "password": "Rightpass1"})
    resp = client.post("/auth/login", json={"email": "a@test.dev", "password": "wrongpass"})
    assert resp.status_code == 401


def test_member_cannot_create_staff(client, member_token):
    resp = client.post(
        "/auth/admin/create-staff",
        json={"name": "X", "email": "x@test.dev", "password": "Pass1234", "role": "staff"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 403


def test_admin_can_create_staff(client, admin_token):
    resp = client.post(
        "/auth/admin/create-staff",
        json={"name": "Staffer", "email": "staffer@test.dev", "password": "Pass1234", "role": "staff"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "staff"


def test_admin_cannot_create_super_admin(client, admin_token):
    resp = client.post("/auth/admin/create-staff", json={"name": "X", "email": "elevated@test.dev", "password": "Pass1234", "role": "super_admin"}, headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 400


def test_refresh_token_issues_new_access_token(client):
    client.post("/auth/register", json={"name": "A", "email": "r@test.dev", "password": "Pass1234"})
    login = client.post("/auth/login", json={"email": "r@test.dev", "password": "Pass1234"})
    refresh_token = login.json()["refresh_token"]

    resp = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_registration_rejects_weak_password(client):
    resp = client.post("/auth/register", json={"name": "A", "email": "weak@test.dev", "password": "weak"})
    assert resp.status_code == 422


def test_cors_allows_website_but_not_unrelated_origin(client):
    headers = {"Origin": "https://stayspace-web.onrender.com", "Access-Control-Request-Method": "POST"}
    allowed = client.options("/auth/login", headers=headers)
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == headers["Origin"]
    headers["Origin"] = "https://unrelated.example"
    assert client.options("/auth/login", headers=headers).status_code == 400


def test_inactive_user_cannot_log_in_or_use_existing_token(client, member_token):
    from app.db.database import SessionLocal
    from app.models.user import User
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "member@test.dev").one()
        user.is_active = False
        db.commit()
    assert client.post("/auth/login", json={"email": "member@test.dev", "password": "Memberpass1"}).status_code == 401
    assert client.get("/users/me", headers={"Authorization": f"Bearer {member_token}"}).status_code == 401


def test_member_can_change_password_securely(client, member_token):
    wrong = client.post("/auth/change-password", json={
        "current_password": "wrongpass", "new_password": "Newpass123",
    }, headers={"Authorization": f"Bearer {member_token}"})
    assert wrong.status_code == 400

    changed = client.post("/auth/change-password", json={
        "current_password": "Memberpass1", "new_password": "Newpass123",
    }, headers={"Authorization": f"Bearer {member_token}"})
    assert changed.status_code == 200

    old_login = client.post("/auth/login", json={"email": "member@test.dev", "password": "Memberpass1"})
    new_login = client.post("/auth/login", json={"email": "member@test.dev", "password": "Newpass123"})
    assert old_login.status_code == 401
    assert new_login.status_code == 200
