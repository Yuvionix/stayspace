def _unit(client, admin_token):
    prop = client.post("/properties", json={"name": "P"}, headers={"Authorization": f"Bearer {admin_token}"}).json()
    building = client.post("/properties/buildings", json={"property_id": prop["id"], "name": "B"},
                            headers={"Authorization": f"Bearer {admin_token}"}).json()
    floor = client.post("/properties/floors", json={"building_id": building["id"], "label": "F1"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()
    return client.post("/units", json={"floor_id": floor["id"], "unit_number": "U1", "monthly_rent": 10000, "deposit_amount": 20000},
                        headers={"Authorization": f"Bearer {admin_token}"}).json()


def test_full_invitation_flow(client, admin_token):
    unit = _unit(client, admin_token)
    invite = client.post("/invitations", json={
        "name": "New Tenant", "email": "newtenant@test.dev", "unit_id": unit["id"], "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert invite.status_code == 200
    token = invite.json()["token"]

    public_view = client.get(f"/invitations/{token}")
    assert public_view.status_code == 200
    assert public_view.json()["status"] == "pending"

    accept = client.post(f"/invitations/{token}/accept", json={"password": "newpass1234"})
    assert accept.status_code == 200
    assert accept.json()["user"]["role"] == "member"
    assert accept.json()["user"]["email"] == "newtenant@test.dev"


def test_cannot_accept_invitation_twice(client, admin_token):
    unit = _unit(client, admin_token)
    invite = client.post("/invitations", json={
        "name": "Tenant2", "email": "tenant2@test.dev", "unit_id": unit["id"],
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()

    client.post(f"/invitations/{invite['token']}/accept", json={"password": "pass1234"})
    second = client.post(f"/invitations/{invite['token']}/accept", json={"password": "pass1234"})
    assert second.status_code == 400


def test_invitation_rejects_duplicate_email(client, admin_token, member_token):
    unit = _unit(client, admin_token)
    resp = client.post("/invitations", json={
        "name": "Dup", "email": "member@test.dev", "unit_id": unit["id"],
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 400


def test_member_cannot_send_invitations(client, member_token):
    resp = client.post("/invitations", json={"name": "X", "email": "x@test.dev", "unit_id": 1},
                        headers={"Authorization": f"Bearer {member_token}"})
    assert resp.status_code == 403


def test_invalid_invitation_token(client):
    resp = client.get("/invitations/not-a-real-token")
    assert resp.status_code == 404
