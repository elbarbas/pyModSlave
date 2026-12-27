import pytest


@pytest.fixture(autouse=True)
def _reset_modules():
    yield
