from api.customers import get_customer


def test_found():
    assert get_customer("7") == (200, {"id": 7, "name": "Lan"})


def test_unknown_id_is_404():
    assert get_customer("99")[0] == 404


def test_malformed_id_is_400():
    assert get_customer("abc")[0] == 400
