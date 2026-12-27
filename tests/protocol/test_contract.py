from tests.support.cases import assert_contract
from tests.support.oracle import crc16_modbus


def test_contract():
    assert_contract()


def test_oracle_vector():
    assert crc16_modbus(b"\x01\x03\x00\x00\x00\x0A") == 0xCDC5
