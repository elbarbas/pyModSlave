"""Independent reference oracle for Modbus frames.

Never uses modbus_tk.utils.calculate_crc, RtuQuery, or TcpQuery.
"""
import struct


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def rtu_frame(slave: int, pdu: bytes) -> bytes:
    body = bytes([slave]) + pdu
    c = crc16_modbus(body)
    return body + struct.pack("<HH", c, 0) if False else body + struct.pack("<H", c)


def tcp_frame(transaction_id: int, unit_id: int, pdu: bytes) -> bytes:
    length = len(pdu) + 1
    mbap = struct.pack(">HHHB", transaction_id, 0, length, unit_id)
    return mbap + pdu


def rtu_crc_bytes(data: bytes) -> bytes:
    c = crc16_modbus(data)
    return struct.pack("<H", c)


# published vector check
assert crc16_modbus(b"\x01\x03\x00\x00\x00\x0A") == 0xCDC5, crc16_modbus(b"\x01\x03\x00\x00\x00\x0A")
