import pytest
from modbus_tk.modbus_rtu import RtuQuery
from modbus_tk.modbus_tcp import TcpQuery, ModbusInvalidMbapError
from modbus_tk import modbus


def test_rtu_parse_request_valid():
    q = RtuQuery()
    pdu = bytes([3, 0, 0, 0, 10])
    frame = bytes([1]) + pdu
    import modbus_tk.utils as u
    crc = u.calculate_crc(frame)
    data = frame + crc.to_bytes(2, "big")
    slave, pdu_out = q.parse_request(data)
    assert slave == 1
    assert pdu_out == pdu


def test_rtu_parse_request_too_short():
    q = RtuQuery()
    with pytest.raises(modbus.ModbusInvalidRequestError):
        q.parse_request(b"\x01\x03")


def test_rtu_parse_request_bad_crc():
    q = RtuQuery()
    frame = bytes([1, 3, 0, 0, 0, 10, 0, 0])
    with pytest.raises(modbus.ModbusInvalidRequestError):
        q.parse_request(frame)


def test_tcp_parse_request_valid():
    q = TcpQuery()
    pdu = bytes([3, 0, 0, 0, 10])
    import struct
    mbap = struct.pack(">HHHB", 1, 0, len(pdu) + 1, 1)
    data = mbap + pdu
    uid, pdu_out = q.parse_request(data)
    assert uid == 1
    assert pdu_out == pdu


def test_tcp_parse_request_short():
    q = TcpQuery()
    with pytest.raises(modbus.ModbusInvalidRequestError):
        q.parse_request(b"\x00\x01\x00\x00\x00")


def test_tcp_parse_request_bad_mbap_length():
    q = TcpQuery()
    import struct
    pdu = bytes([3, 0, 0, 0, 10])
    mbap = struct.pack(">HHHB", 1, 0, len(pdu) + 5, 1)
    data = mbap + pdu
    with pytest.raises(ModbusInvalidMbapError):
        q.parse_request(data)
