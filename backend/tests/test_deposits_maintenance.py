def _active_lease(client, admin_token, deposit_amount=20000):
    prop = client.post("/properties", json={"name": "P"}, headers={"Authorization": f"Bearer {admin_token}"}).json()
    building = client.post("/properties/buildings", json={"property_id": prop["id"], "name": "B"},
                            headers={"Authorization": f"Bearer {admin_token}"}).json()
    floor = client.post("/properties/floors", json={"building_id": building["id"], "label": "F1"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()
    unit = client.post("/units", json={"floor_id": floor["id"], "unit_number": "U1", "monthly_rent": 10000, "deposit_amount": deposit_amount},
                        headers={"Authorization": f"Bearer {admin_token}"}).json()

    client.post("/auth/register", json={"name": "Tenant", "email": "depotenant@test.dev", "password": "Pass1234"})
    login = client.post("/auth/login", json={"email": "depotenant@test.dev", "password": "Pass1234"})
    tenant_token = login.json()["access_token"]
    tenant = client.get("/users/me", headers={"Authorization": f"Bearer {tenant_token}"}).json()

    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01",
        "monthly_rent": 10000, "deposit_amount": deposit_amount,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})
    return lease, tenant_token


def test_deposit_record_and_settlement_math(client, admin_token):
    lease, _ = _active_lease(client, admin_token, deposit_amount=20000)
    client.post(f"/deposits/leases/{lease['id']}/record", headers={"Authorization": f"Bearer {admin_token}"})

    settle = client.post(f"/deposits/leases/{lease['id']}/settle", json={
        "outstanding_rent": 3000, "damage_deductions": 2000, "deduction_notes": "Broken window",
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert settle.status_code == 200
    assert settle.json()["refund_amount"] == 15000  # 20000 - 3000 - 2000


def test_settlement_deduction_requires_reason(client, admin_token):
    lease, _ = _active_lease(client, admin_token)
    client.post(f"/deposits/leases/{lease['id']}/record", headers={"Authorization": f"Bearer {admin_token}"})
    resp = client.post(f"/deposits/leases/{lease['id']}/settle", json={
        "outstanding_rent": 0, "damage_deductions": 5000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 400


def test_finalized_settlement_is_immutable(client, admin_token):
    lease, _ = _active_lease(client, admin_token)
    client.post(f"/deposits/leases/{lease['id']}/record", headers={"Authorization": f"Bearer {admin_token}"})
    settlement = client.post(f"/deposits/leases/{lease['id']}/settle", json={
        "outstanding_rent": 0, "damage_deductions": 0,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()

    finalize1 = client.post(f"/deposits/settlements/{settlement['id']}/finalize", headers={"Authorization": f"Bearer {admin_token}"})
    assert finalize1.status_code == 200
    assert finalize1.json()["finalized"] is True

    finalize2 = client.post(f"/deposits/settlements/{settlement['id']}/finalize", headers={"Authorization": f"Bearer {admin_token}"})
    assert finalize2.status_code == 400

    recompute = client.post(f"/deposits/leases/{lease['id']}/settle", json={
        "outstanding_rent": 500, "damage_deductions": 0,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert recompute.status_code == 400


def test_maintenance_request_auto_classified(client, admin_token):
    lease, tenant_token = _active_lease(client, admin_token)
    resp = client.post("/maintenance", json={
        "lease_id": lease["id"], "title": "Leak", "description": "There is a water leak from the ceiling in the bathroom",
    }, headers={"Authorization": f"Bearer {tenant_token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] in {"plumbing", "electrical", "internet", "water", "ac", "appliance", "furniture", "structural", "security", "other"}
    assert body["status"] == "open"


def test_maintenance_emergency_keyword_flagged(client, admin_token):
    lease, tenant_token = _active_lease(client, admin_token)
    resp = client.post("/maintenance", json={
        "lease_id": lease["id"], "title": "Fire risk", "description": "I smell smoke and see sparks near the meter, possible fire",
    }, headers={"Authorization": f"Bearer {tenant_token}"})
    assert resp.json()["priority"] == "emergency"


def test_maintenance_advance_workflow(client, admin_token):
    lease, tenant_token = _active_lease(client, admin_token)
    req = client.post("/maintenance", json={
        "lease_id": lease["id"], "title": "Tap", "description": "dripping tap",
    }, headers={"Authorization": f"Bearer {tenant_token}"}).json()

    r1 = client.post(f"/maintenance/{req['id']}/advance", headers={"Authorization": f"Bearer {admin_token}"})
    assert r1.json()["status"] == "assigned"
    r2 = client.post(f"/maintenance/{req['id']}/advance", headers={"Authorization": f"Bearer {admin_token}"})
    assert r2.json()["status"] == "in_progress"
    r3 = client.post(f"/maintenance/{req['id']}/advance", headers={"Authorization": f"Bearer {admin_token}"})
    assert r3.json()["status"] == "resolved"
    assert r3.json()["resolved_at"] is not None


def test_tenant_only_sees_own_maintenance(client, admin_token):
    lease, tenant_token = _active_lease(client, admin_token)
    client.post("/maintenance", json={"lease_id": lease["id"], "title": "T", "description": "d"},
                headers={"Authorization": f"Bearer {tenant_token}"})
    resp = client.get("/maintenance", headers={"Authorization": f"Bearer {tenant_token}"})
    assert len(resp.json()) == 1
