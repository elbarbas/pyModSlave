from tests.support.databank import make_databank


def test_make_databank():
    db = make_databank((1, 2))
    assert 1 in db._slaves and 2 in db._slaves
