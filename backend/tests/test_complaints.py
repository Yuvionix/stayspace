def test_complaint_is_auto_categorized(client, member_token):
    resp = client.post(
        "/complaints",
        json={"text": "The kitchen tap is leaking badly and water is everywhere"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] in {"plumbing", "electrical", "security", "housekeeping", "other"}
    assert body["urgency"] in {"low", "medium", "high"}


def test_urgent_keywords_flagged_high(client, member_token):
    resp = client.post(
        "/complaints",
        json={"text": "There is smoke and a gas leak smell near the meter room"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.json()["urgency"] == "high"


def test_member_cannot_update_complaint_status(client, member_token):
    created = client.post("/complaints", json={"text": "test issue"},
                           headers={"Authorization": f"Bearer {member_token}"})
    complaint_id = created.json()["id"]
    resp = client.patch(
        f"/complaints/{complaint_id}/status",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 403


def test_admin_can_update_complaint_status(client, admin_token, member_token):
    from app.db.database import SessionLocal
    from app.models.user import User

    org = client.post("/organizations", json={"name": "Test Org", "slug": "test-org"},
                      headers={"Authorization": f"Bearer {admin_token}"}).json()
    with SessionLocal() as db:
        db.query(User).filter(User.email == "member@test.dev").first().organization_id = org["id"]
        db.commit()
    created = client.post("/complaints", json={"text": "test issue"},
                           headers={"Authorization": f"Bearer {member_token}"})
    complaint_id = created.json()["id"]
    resp = client.patch(
        f"/complaints/{complaint_id}/status",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "resolved"


def test_member_only_sees_own_complaints(client, admin_token, member_token):
    client.post("/complaints", json={"text": "member's own issue"},
                headers={"Authorization": f"Bearer {member_token}"})
    resp = client.get("/complaints", headers={"Authorization": f"Bearer {member_token}"})
    assert len(resp.json()) == 1
