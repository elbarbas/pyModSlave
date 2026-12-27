from tests.support.databank import make_slave


def test_make_slave():
    s = make_slave()
    assert s._id == 1
