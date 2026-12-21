from app.db.database import SessionLocal
from app.models.organization import Organization
from app.models.user import User, Role


def _create_org_and_user(db, slug, email):
    org = Organization(name=slug.replace("-", " ").title(), slug=slug)
    db.add(org)
    db.commit()
    db.refresh(org)

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise AssertionError(f"User {email} not found")
    user.organization_id = org.id
    db.commit()
    return org, user


def test_property_listing_is_scoped_to_organization(client, admin_token):
    org_a = client.post(
        "/organizations",
        json={"name": "Org A", "slug": "org-a"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert org_a.status_code == 201

    reg = client.post(
        "/auth/register",
        json={"name": "Org B Admin", "email": "crossorg@test.dev", "password": "Adminpass1", "role": "admin"},
    )
    assert reg.status_code == 201

    db = SessionLocal()
    org_b, user_b = _create_org_and_user(db, "org-b", "crossorg@test.dev")
    org_b_id = org_b.id
    user_b.role = Role.admin
    db.commit()
    db.close()

    login = client.post(
        "/auth/login",
        json={"email": "crossorg@test.dev", "password": "Adminpass1"},
    )
    assert login.status_code == 200
    org_b_token = login.json()["access_token"]

    prop = client.post(
        "/properties",
        json={"name": "Org B Property", "property_type": "apartment"},
        headers={"Authorization": f"Bearer {org_b_token}"},
    )
    assert prop.status_code == 201
    prop_id = prop.json()["id"]
    headers_b = {"Authorization": f"Bearer {org_b_token}"}
    building = client.post("/properties/buildings", json={"property_id": prop_id, "name": "B"}, headers=headers_b).json()
    floor = client.post("/properties/floors", json={"building_id": building["id"], "label": "F"}, headers=headers_b).json()
    unit = client.post("/units", json={"floor_id": floor["id"], "unit_number": "B1", "monthly_rent": 10000}, headers=headers_b).json()

    resp = client.get(
        "/properties",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    ids = {item["id"] for item in resp.json()}
    assert prop_id not in ids
    assert client.post(f"/properties/{prop_id}/archive", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 403
    headers_a = {"Authorization": f"Bearer {admin_token}"}
    assert client.post("/units", json={"floor_id": floor["id"], "unit_number": "B2", "monthly_rent": 10000}, headers=headers_a).status_code == 403
    assert client.patch(f"/units/{unit['id']}", json={"monthly_rent": 1}, headers=headers_a).status_code == 403
    assert client.post("/units/beds", json={"unit_id": unit["id"], "label": "A"}, headers=headers_a).status_code == 403
    assert client.get(f"/units/{unit['id']}/beds", headers=headers_a).status_code == 403
    assert client.get(f"/units/{unit['id']}/pricing-suggestion", headers=headers_a).status_code == 403

    assert client.post("/auth/register", json={"name": "Tenant B", "email": "tenant-b@test.dev", "password": "Pass1234"}).status_code == 201
    tenant_login = client.post("/auth/login", json={"email": "tenant-b@test.dev", "password": "Pass1234"}).json()
    tenant_headers = {"Authorization": f"Bearer {tenant_login['access_token']}"}
    lease = client.post("/leases", json={"unit_id": unit["id"], "tenant_id": tenant_login["user"]["id"], "start_date": "2026-01-01", "monthly_rent": 10000}, headers=headers_b).json()
    assert client.patch(f"/leases/{lease['id']}/status", json={"status": "active"}, headers=headers_b).status_code == 200
    invoice = client.post("/rent/invoices/generate", json={"period": "2026-11"}, headers=headers_b).json()[0]
    payment = client.post("/rent/payments", json={"invoice_id": invoice["id"], "amount": 5000}, headers=tenant_headers).json()
    assert client.get("/rent/invoices", headers=headers_a).json() == []
    assert client.get("/rent/payments", headers=headers_a).json() == []
    assert client.post(f"/rent/payments/{payment['id']}/verify", headers=headers_a).status_code == 403
    assert client.get(f"/rent/invoices/{invoice['id']}/receipt", headers=headers_a).status_code == 403

    profile = client.put("/tenant-profile/me", json={"full_name": "Tenant B", "age": 25, "origin_city": "Pune", "purpose_of_stay": "Work"}, headers=tenant_headers)
    assert profile.status_code == 200
    complaint = client.post("/complaints", json={"text": "Water leak in the room", "lease_id": lease["id"]}, headers=tenant_headers)
    assert complaint.status_code == 200
    request = client.post("/maintenance", json={"lease_id": lease["id"], "title": "Water leak", "description": "A pipe is leaking"}, headers=tenant_headers)
    assert request.status_code == 200
    complaint_id = complaint.json()["id"]
    request_id = request.json()["id"]
    assert complaint_id in {item["id"] for item in client.get("/complaints", headers=headers_b).json()}
    assert request_id in {item["id"] for item in client.get("/maintenance", headers=headers_b).json()}
    assert client.get("/complaints", headers=headers_a).json() == []
    assert client.get("/maintenance", headers=headers_a).json() == []
    assert client.patch(f"/complaints/{complaint_id}/status", json={"status": "resolved"}, headers=headers_a).status_code == 404
    assert client.patch(f"/maintenance/{request_id}", json={"status": "resolved"}, headers=headers_a).status_code == 404
    assert client.post(f"/maintenance/{request_id}/advance", headers=headers_a).status_code == 404
    assert client.post("/maintenance", json={"lease_id": lease["id"], "title": "Leak", "description": "Leaking pipe"}, headers=headers_a).status_code == 403

    orgs = client.get("/organizations", headers={"Authorization": f"Bearer {admin_token}"})
    assert orgs.status_code == 200
    assert org_b_id not in {org["id"] for org in orgs.json()}
    assert client.get(f"/organizations/{org_b_id}", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 403

    with SessionLocal() as fresh_db:
        fresh_user = fresh_db.query(User).filter(User.email == "crossorg@test.dev").first()
        assert fresh_user is not None
        fresh_org = fresh_db.query(Organization).filter(Organization.slug == "org-b").first()
        assert fresh_org is not None
        assert fresh_user.organization_id == fresh_org.id
