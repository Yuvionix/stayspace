def test_register_forces_member_role(client):
    resp = client.post("/auth/register", json={
        "name": "Sneaky", "email": "sneaky@test.dev", "password": "pass1234", "role": "admin",
    })
    assert resp.status_code == 201
    assert resp.json()["role"] == "member"  # role from payload must be ignored


def test_duplicate_email_rejected(client):
    payload = {"name": "A", "email": "dup@test.dev", "password": "pass1234"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 400


def test_login_wrong_password(client):
    client.post("/auth/register", json={"name": "A", "email": "a@test.dev", "password": "rightpass"})
    resp = client.post("/auth/login", json={"email": "a@test.dev", "password": "wrongpass"})
    assert resp.status_code == 401


def test_member_cannot_create_staff(client, member_token):
    resp = client.post(
        "/auth/admin/create-staff",
        json={"name": "X", "email": "x@test.dev", "password": "pass1234", "role": "staff"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 403


def test_admin_can_create_staff(client, admin_token):
    resp = client.post(
        "/auth/admin/create-staff",
        json={"name": "Staffer", "email": "staffer@test.dev", "password": "pass1234", "role": "staff"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "staff"


def test_refresh_token_issues_new_access_token(client):
    client.post("/auth/register", json={"name": "A", "email": "r@test.dev", "password": "pass1234"})
    login = client.post("/auth/login", json={"email": "r@test.dev", "password": "pass1234"})
    refresh_token = login.json()["refresh_token"]

    resp = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_member_can_change_password_securely(client, member_token):
    wrong = client.post("/auth/change-password", json={
        "current_password": "wrongpass", "new_password": "Newpass123",
    }, headers={"Authorization": f"Bearer {member_token}"})
    assert wrong.status_code == 400

    changed = client.post("/auth/change-password", json={
        "current_password": "memberpass", "new_password": "Newpass123",
    }, headers={"Authorization": f"Bearer {member_token}"})
    assert changed.status_code == 200

    old_login = client.post("/auth/login", json={"email": "member@test.dev", "password": "memberpass"})
    new_login = client.post("/auth/login", json={"email": "member@test.dev", "password": "Newpass123"})
    assert old_login.status_code == 401
    assert new_login.status_code == 200
