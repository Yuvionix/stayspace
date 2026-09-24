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
        json={"name": "Org B Admin", "email": "crossorg@test.dev", "password": "adminpass", "role": "admin"},
    )
    assert reg.status_code == 201

    db = SessionLocal()
    org_b, user_b = _create_org_and_user(db, "org-b", "crossorg@test.dev")
    user_b.role = Role.admin
    db.commit()
    db.close()

    login = client.post(
        "/auth/login",
        json={"email": "crossorg@test.dev", "password": "adminpass"},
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

    resp = client.get(
        "/properties",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    ids = {item["id"] for item in resp.json()}
    assert prop_id not in ids

    with SessionLocal() as fresh_db:
        fresh_user = fresh_db.query(User).filter(User.email == "crossorg@test.dev").first()
        assert fresh_user is not None
        fresh_org = fresh_db.query(Organization).filter(Organization.slug == "org-b").first()
        assert fresh_org is not None
        assert fresh_user.organization_id == fresh_org.id
