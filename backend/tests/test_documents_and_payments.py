import io


def test_staff_can_create_tenant_account(client, admin_token):
    resp = client.post(
        "/auth/staff/create-guest",
        json={"name": "Walk-in Tenant", "email": "walkin@test.dev", "password": "Pass1234", "role": "member"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "member"


def test_staff_create_guest_rejects_non_tenant_role(client, admin_token):
    resp = client.post(
        "/auth/staff/create-guest",
        json={"name": "Sneaky", "email": "sneaky2@test.dev", "password": "Pass1234", "role": "staff"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 400


def test_member_cannot_create_tenant_accounts(client, member_token):
    resp = client.post(
        "/auth/staff/create-guest",
        json={"name": "X", "email": "x2@test.dev", "password": "Pass1234", "role": "member"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 403


def test_document_upload_and_review_flow(client, admin_token, member_token):
    file_bytes = io.BytesIO(b"%PDF-1.4 fake pdf content")
    resp = client.post(
        "/documents/upload",
        data={"doc_type": "aadhar"},
        files={"file": ("id.pdf", file_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 200
    doc = resp.json()
    assert doc["status"] == "pending"

    mine = client.get("/documents/me", headers={"Authorization": f"Bearer {member_token}"})
    assert len(mine.json()) == 1

    pending = client.get("/documents?status=pending", headers={"Authorization": f"Bearer {admin_token}"})
    assert len(pending.json()) == 1

    verify = client.patch(
        f"/documents/{doc['id']}/status",
        json={"status": "verified"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert verify.status_code == 200
    assert verify.json()["status"] == "verified"


def test_document_rejection_requires_reason(client, admin_token, member_token):
    file_bytes = io.BytesIO(b"%PDF-1.4 fake")
    created = client.post(
        "/documents/upload",
        data={"doc_type": "passport"},
        files={"file": ("p.pdf", file_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    doc_id = created.json()["id"]
    resp = client.patch(
        f"/documents/{doc_id}/status",
        json={"status": "rejected"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 400


def test_document_rejects_disallowed_file_type(client, member_token):
    file_bytes = io.BytesIO(b"not a real doc")
    resp = client.post(
        "/documents/upload",
        data={"doc_type": "aadhar"},
        files={"file": ("virus.exe", file_bytes, "application/x-msdownload")},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 400


def test_member_cannot_see_others_document_file(client, admin_token, member_token):
    file_bytes = io.BytesIO(b"%PDF-1.4 fake")
    created = client.post(
        "/documents/upload",
        data={"doc_type": "aadhar"},
        files={"file": ("id.pdf", file_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    doc_id = created.json()["id"]

    client.post("/auth/register", json={"name": "Other", "email": "other2@test.dev", "password": "Pass1234"})
    other_login = client.post("/auth/login", json={"email": "other2@test.dev", "password": "Pass1234"})
    other_token = other_login.json()["access_token"]

    resp = client.get(f"/documents/{doc_id}/file", headers={"Authorization": f"Bearer {other_token}"})
    assert resp.status_code == 403


def test_payment_details_upsert_and_fetch(client, member_token):
    resp = client.put(
        "/payment-details/me",
        json={"account_holder_name": "Test Tenant", "bank_name": "SBI", "account_number": "1234567890", "ifsc_code": "SBIN0001"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["account_number"] == "1234567890"

    fetched = client.get("/payment-details/me", headers={"Authorization": f"Bearer {member_token}"})
    assert fetched.status_code == 200
    assert fetched.json()["bank_name"] == "SBI"


def test_payment_details_missing_returns_404(client, admin_token):
    resp = client.get("/payment-details/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 404


def test_admin_sees_masked_account_number(client, admin_token, member_token):
    client.put(
        "/payment-details/me",
        json={"account_holder_name": "Test", "bank_name": "SBI", "account_number": "1234567890", "ifsc_code": "SBIN0001"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    users_resp = client.get("/users", headers={"Authorization": f"Bearer {admin_token}"})
    member_user = next(u for u in users_resp.json() if u["email"] == "member@test.dev")

    resp = client.get(f"/payment-details/{member_user['id']}", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["account_number"] == "******7890"
