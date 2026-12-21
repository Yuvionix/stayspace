def _setup_unit(client, admin_token):
    prop = client.post("/properties", json={"name": "P"}, headers={"Authorization": f"Bearer {admin_token}"}).json()
    building = client.post("/properties/buildings", json={"property_id": prop["id"], "name": "B"},
                            headers={"Authorization": f"Bearer {admin_token}"}).json()
    floor = client.post("/properties/floors", json={"building_id": building["id"], "label": "F1"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()
    unit = client.post("/units", json={"floor_id": floor["id"], "unit_number": "U1", "monthly_rent": 10000, "deposit_amount": 20000},
                        headers={"Authorization": f"Bearer {admin_token}"}).json()
    return unit


def _make_tenant(client, email="tenant1@test.dev"):
    client.post("/auth/register", json={"name": "Tenant", "email": email, "password": "Pass1234"})
    login = client.post("/auth/login", json={"email": email, "password": "Pass1234"})
    user = client.get("/users/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"}).json()
    return user, login.json()["access_token"]


def test_create_and_activate_lease(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client)

    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000, "deposit_amount": 20000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    assert lease["status"] == "draft"

    activated = client.patch(f"/leases/{lease['id']}/status", json={"status": "active"},
                              headers={"Authorization": f"Bearer {admin_token}"})
    assert activated.status_code == 200
    assert activated.json()["status"] == "active"

    unit_after = client.get(f"/units/{unit['id']}").json()
    assert unit_after["status"] == "occupied"


def test_overlapping_lease_on_same_unit_rejected_at_activation(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant1, _ = _make_tenant(client, "t1@test.dev")
    tenant2, _ = _make_tenant(client, "t2@test.dev")

    lease1 = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant1["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease1['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})

    # unit is now actively, open-endedly leased — a second lease request
    # against it is a real conflict and should be rejected immediately,
    # not left to sit as a draft
    resp = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant2["id"], "start_date": "2026-11-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 409


def test_two_draft_lease_requests_for_a_free_unit_can_both_be_created(client, admin_token):
    """Unlike an already-active lease, an unclaimed unit can have more than
    one prospective (draft) lease — the owner picks which to activate."""
    unit = _setup_unit(client, admin_token)
    tenant1, _ = _make_tenant(client, "d1@test.dev")
    tenant2, _ = _make_tenant(client, "d2@test.dev")

    lease1 = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant1["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    lease2 = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant2["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert lease1.status_code == 200
    assert lease2.status_code == 200

    activate1 = client.patch(f"/leases/{lease1.json()['id']}/status", json={"status": "active"},
                              headers={"Authorization": f"Bearer {admin_token}"})
    assert activate1.status_code == 200

    activate2 = client.patch(f"/leases/{lease2.json()['id']}/status", json={"status": "active"},
                              headers={"Authorization": f"Bearer {admin_token}"})
    assert activate2.status_code == 409


def test_tenant_only_sees_own_leases(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client)
    client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"})

    resp = client.get("/leases", headers={"Authorization": f"Bearer {tenant_token}"})
    assert len(resp.json()) == 1


def test_tenant_requests_move_out(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client)
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})

    resp = client.post(f"/leases/{lease['id']}/request-move-out", headers={"Authorization": f"Bearer {tenant_token}"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "notice_given"


def test_rent_invoice_generation_is_idempotent(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, _ = _make_tenant(client)
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})

    first = client.post("/rent/invoices/generate", json={"period": "2026-10"}, headers={"Authorization": f"Bearer {admin_token}"})
    second = client.post("/rent/invoices/generate", json={"period": "2026-10"}, headers={"Authorization": f"Bearer {admin_token}"})
    assert len(first.json()) == 1
    assert len(second.json()) == 0


def test_tenant_profile_and_day_level_manual_invoice(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client, "profile@test.dev")
    profile = client.put("/tenant-profile/me", json={
        "full_name": "Profile Tenant",
        "age": 29,
        "origin_city": "Pune",
        "purpose_of_stay": "Work",
        "occupation": "Engineer",
        "permanent_address": "Pune",
        "guardian_name": "Parent",
        "guardian_phone": "9999999999",
    }, headers={"Authorization": f"Bearer {tenant_token}"})
    assert profile.status_code == 200
    assert client.get("/tenant-profile/me", headers={"Authorization": f"Bearer {tenant_token}"}).json()["origin_city"] == "Pune"

    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})
    invoice = client.post("/rent/invoices/generate", json={
        "period": "05-11-2026", "tenant_name": "Profile Tenant", "unit_id": unit["id"], "amount": 11000,
    }, headers={"Authorization": f"Bearer {admin_token}"})
    assert invoice.status_code == 200
    assert invoice.json()[0]["period"] == "05-11-2026"
    assert invoice.json()[0]["tenant_name"] == "Profile Tenant"
    assert invoice.json()[0]["amount"] == 11000


def test_payment_updates_invoice_status(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client)
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})
    invoice = client.post("/rent/invoices/generate", json={"period": "2026-10"}, headers={"Authorization": f"Bearer {admin_token}"}).json()[0]

    invalid = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 0},
                          headers={"Authorization": f"Bearer {tenant_token}"})
    assert invalid.status_code == 422
    partial = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 6000},
                           headers={"Authorization": f"Bearer {tenant_token}"})
    assert partial.status_code == 200
    assert partial.json()["status"] == "pending"
    assert client.get("/rent/payments/mine", headers={"Authorization": f"Bearer {tenant_token}"}).json()[0]["id"] == partial.json()["id"]
    assert client.get(f"/rent/invoices/{invoice['id']}/receipt", headers={"Authorization": f"Bearer {tenant_token}"}).json()["payments"] == []
    assert client.get("/rent/invoices", headers={"Authorization": f"Bearer {tenant_token}"}).json()[0]["amount_paid"] == 0
    assert client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 1000}, headers={"Authorization": f"Bearer {tenant_token}"}).status_code == 409
    assert client.post(f"/rent/payments/{partial.json()['id']}/verify", headers={"Authorization": f"Bearer {tenant_token}"}).status_code == 403
    assert client.post(f"/rent/payments/{partial.json()['id']}/reject", json={"reason": "Not found in records"}, headers={"Authorization": f"Bearer {tenant_token}"}).status_code == 403
    rejected = client.post(f"/rent/payments/{partial.json()['id']}/reject", json={"reason": "Not found in records"}, headers={"Authorization": f"Bearer {admin_token}"})
    assert rejected.status_code == 200 and rejected.json()["status"] == "failed"
    assert client.get("/rent/invoices", headers={"Authorization": f"Bearer {tenant_token}"}).json()[0]["amount_paid"] == 0
    partial = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 6000}, headers={"Authorization": f"Bearer {tenant_token}"})
    assert partial.status_code == 200
    assert len(client.get("/rent/payments", headers={"Authorization": f"Bearer {admin_token}"}).json()) == 1
    assert client.post(f"/rent/payments/{partial.json()['id']}/verify", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200
    assert client.get("/rent/payments/mine", headers={"Authorization": f"Bearer {tenant_token}"}).json() == []
    assert client.post(f"/rent/payments/{partial.json()['id']}/verify", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 409
    mid_invoice = client.get("/rent/invoices", headers={"Authorization": f"Bearer {tenant_token}"}).json()[0]
    assert mid_invoice["status"] == "partially_paid"
    assert mid_invoice["amount_paid"] == 6000

    final = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 4000},
                        headers={"Authorization": f"Bearer {tenant_token}"})
    assert final.status_code == 200
    assert client.post(f"/rent/payments/{final.json()['id']}/verify", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200
    final_invoice = client.get("/rent/invoices", headers={"Authorization": f"Bearer {tenant_token}"}).json()[0]
    assert final_invoice["status"] == "paid"


def test_renter_can_upload_payment_proof(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, tenant_token = _make_tenant(client, "proof@test.dev")
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})
    invoice = client.post("/rent/invoices/generate", json={"period": "05-11-2026"}, headers={"Authorization": f"Bearer {admin_token}"}).json()[0]
    payment = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 10000}, headers={"Authorization": f"Bearer {tenant_token}"}).json()
    proof = client.post(f"/rent/payments/{payment['id']}/proof", files={"file": ("receipt.pdf", b"%PDF proof", "application/pdf")}, headers={"Authorization": f"Bearer {tenant_token}"})
    assert proof.status_code == 200
    assert proof.json()["proof_filename"] == "receipt.pdf"
    assert client.post(f"/rent/payments/{payment['id']}/proof", files={"file": ("again.pdf", b"%PDF proof", "application/pdf")}, headers={"Authorization": f"Bearer {tenant_token}"}).status_code == 409
    assert client.get(f"/rent/payments/{payment['id']}/proof", headers={"Authorization": f"Bearer {tenant_token}"}).status_code == 403
    assert client.get(f"/rent/payments/{payment['id']}/proof", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200


def test_tenant_cannot_pay_someone_elses_invoice(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, _ = _make_tenant(client, "owner_of_invoice@test.dev")
    other, other_token = _make_tenant(client, "outsider@test.dev")
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})
    invoice = client.post("/rent/invoices/generate", json={"period": "2026-10"}, headers={"Authorization": f"Bearer {admin_token}"}).json()[0]

    resp = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 10000},
                        headers={"Authorization": f"Bearer {other_token}"})
    assert resp.status_code == 403


def test_default_risk_endpoint(client, admin_token):
    unit = _setup_unit(client, admin_token)
    tenant, _ = _make_tenant(client)
    lease = client.post("/leases", json={
        "unit_id": unit["id"], "tenant_id": tenant["id"], "start_date": "2026-10-01", "monthly_rent": 10000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()

    resp = client.get(f"/rent/default-risk/{lease['id']}", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert 0 <= resp.json()["risk_score"] <= 100


def test_shared_unit_shows_unavailable_only_when_all_beds_taken(client, admin_token):
    unit = _setup_unit(client, admin_token)
    bed_a = client.post("/units/beds", json={"unit_id": unit["id"], "label": "Bed A"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()
    bed_b = client.post("/units/beds", json={"unit_id": unit["id"], "label": "Bed B"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()

    tenant1, _ = _make_tenant(client, "bed1@test.dev")
    lease1 = client.post("/leases", json={
        "unit_id": unit["id"], "bed_id": bed_a["id"], "tenant_id": tenant1["id"],
        "start_date": "2026-10-01", "monthly_rent": 5000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease1['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})

    # one bed taken, one free — unit should still show as available
    after_first = client.get(f"/units/{unit['id']}").json()
    assert after_first["status"] == "available"

    tenant2, _ = _make_tenant(client, "bed2@test.dev")
    lease2 = client.post("/leases", json={
        "unit_id": unit["id"], "bed_id": bed_b["id"], "tenant_id": tenant2["id"],
        "start_date": "2026-10-01", "monthly_rent": 5000,
    }, headers={"Authorization": f"Bearer {admin_token}"}).json()
    client.patch(f"/leases/{lease2['id']}/status", json={"status": "active"}, headers={"Authorization": f"Bearer {admin_token}"})

    # both beds taken now — unit should drop off the public listing
    after_both = client.get(f"/units/{unit['id']}").json()
    assert after_both["status"] == "occupied"
    public_listing = client.get("/units").json()
    assert unit["id"] not in [u["id"] for u in public_listing]
