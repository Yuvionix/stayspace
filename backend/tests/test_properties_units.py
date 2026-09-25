def _make_property_chain(client, admin_token):
    prop = client.post("/properties", json={"name": "Test Property", "property_type": "apartment"},
                        headers={"Authorization": f"Bearer {admin_token}"}).json()
    building = client.post("/properties/buildings", json={"property_id": prop["id"], "name": "Block A"},
                            headers={"Authorization": f"Bearer {admin_token}"}).json()
    floor = client.post("/properties/floors", json={"building_id": building["id"], "label": "1st Floor"},
                         headers={"Authorization": f"Bearer {admin_token}"}).json()
    return prop, building, floor


def _make_unit(client, admin_token, floor_id, **overrides):
    payload = {"floor_id": floor_id, "unit_number": "T-101", "unit_type": "room",
               "monthly_rent": 10000, "deposit_amount": 20000}
    payload.update(overrides)
    return client.post("/units", json=payload, headers={"Authorization": f"Bearer {admin_token}"}).json()


def test_property_hierarchy_creation(client, admin_token):
    prop, building, floor = _make_property_chain(client, admin_token)
    assert prop["status"] == "active"
    assert building["property_id"] == prop["id"]
    assert floor["building_id"] == building["id"]


def test_owner_can_create_first_property_without_existing_organization(client, admin_token):
    response = client.post("/properties", json={"name": "First Property", "property_type": "apartment"}, headers={"Authorization": f"Bearer {admin_token}"})
    assert response.status_code == 201
    assert client.get("/properties", headers={"Authorization": f"Bearer {admin_token}"}).json()[0]["name"] == "First Property"


def test_member_cannot_create_property(client, member_token):
    resp = client.post("/properties", json={"name": "X"}, headers={"Authorization": f"Bearer {member_token}"})
    assert resp.status_code == 403


def test_staff_cannot_create_property_owner_only(client, staff_token):
    """Property creation is owner-only per the spec's role table — staff
    can manage tenants/maintenance but not the property structure itself."""
    resp = client.post("/properties", json={"name": "X"}, headers={"Authorization": f"Bearer {staff_token}"})
    assert resp.status_code == 403


def test_browse_units_no_auth(client, admin_token):
    _, _, floor = _make_property_chain(client, admin_token)
    _make_unit(client, admin_token, floor["id"])
    resp = client.get("/units")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_public_browse_only_shows_available_units(client, admin_token):
    """A unit that's occupied shouldn't show up on the public listing —
    only /units/all (owner/manager, authenticated) sees everything."""
    _, _, floor = _make_property_chain(client, admin_token)
    unit = _make_unit(client, admin_token, floor["id"])
    client.patch(f"/units/{unit['id']}", json={"status": "occupied"}, headers={"Authorization": f"Bearer {admin_token}"})

    public_resp = client.get("/units")
    assert len(public_resp.json()) == 0

    all_resp = client.get("/units/all", headers={"Authorization": f"Bearer {admin_token}"})
    assert len(all_resp.json()) == 1


def test_member_cannot_list_all_units(client, admin_token, member_token):
    _, _, floor = _make_property_chain(client, admin_token)
    _make_unit(client, admin_token, floor["id"])
    resp = client.get("/units/all", headers={"Authorization": f"Bearer {member_token}"})
    assert resp.status_code == 403


def test_unit_recommendation_ranks_by_fit(client, admin_token):
    _, _, floor = _make_property_chain(client, admin_token)
    _make_unit(client, admin_token, floor["id"], unit_number="Budget", monthly_rent=6000, has_ac=False)
    _make_unit(client, admin_token, floor["id"], unit_number="Premium", monthly_rent=9500, has_ac=True, has_attached_bath=True)

    resp = client.post("/units/recommendations", params={
        "budget": 10000, "wants_ac": True, "wants_attached_bath": True, "wants_food": False,
    })
    assert resp.status_code == 200
    ranked = resp.json()
    assert ranked[0]["unit"]["unit_number"] == "Premium"


def test_add_bed_to_shared_unit(client, admin_token):
    _, _, floor = _make_property_chain(client, admin_token)
    unit = _make_unit(client, admin_token, floor["id"], unit_type="room", max_occupancy=2)
    bed = client.post("/units/beds", json={"unit_id": unit["id"], "label": "Bed A"},
                       headers={"Authorization": f"Bearer {admin_token}"})
    assert bed.status_code == 200
    beds = client.get(f"/units/{unit['id']}/beds", headers={"Authorization": f"Bearer {admin_token}"})
    assert len(beds.json()) == 1
