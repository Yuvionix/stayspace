from app.services.ai.assistant import answer


def test_unverified_deposit_policy_refers_to_office():
    result = answer("When is the security deposit due?", [], [])
    assert "office" in result.lower()
    assert "7 days" not in result
    assert "one month" not in result


def test_unverified_pet_policy_refers_to_office():
    result = answer("Are pets allowed?", [], [])
    assert "office" in result.lower()
    assert "allowed" not in result.lower()
