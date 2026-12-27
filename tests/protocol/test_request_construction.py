import pytest
from tests.support.scripted_master import ScriptedRtuMaster, ScriptedTcpMaster
from tests.support.oracle import tcp_frame, rtu_frame

FC = [1,2,3,4,5,6,7,15,16,22,23]


def test_rtu_send_captured():
    m = ScriptedRtuMaster(response=b"")
    m._send(b"\x01\x03\x00\x00\x00\x0A")
    assert m.sent == [b"\x01\x03\x00\x00\x00\x0A"]


def test_tcp_send_captured():
    m = ScriptedTcpMaster(response=b"")
    m._send(b"\x00\x01\x00\x00\x00\x06\x01\x03\x00\x00\x00\x0A")
    assert m.sent[-1].endswith(b"\x01\x03\x00\x00\x00\x0A")
