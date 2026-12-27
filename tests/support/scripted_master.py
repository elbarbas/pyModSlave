"""Scripted master that captures outgoing bytes and returns scripted bytes."""


class _FakeSerial:
    def __init__(self):
        self.name = "fake"
        self.is_open = True
        self.baudrate = 9600
        self.timeout = 1.0
        self.inter_byte_timeout = 0.0

    def open(self): self.is_open = True
    def close(self): self.is_open = False
    def read(self, n): return b""
    def write(self, b): return len(b)
    def flush(self): pass
    def reset_input_buffer(self): pass
    def reset_output_buffer(self): pass


from modbus_tk.modbus_rtu import RtuMaster
from modbus_tk.modbus_tcp import TcpMaster


class ScriptedRtuMaster(RtuMaster):
    def __init__(self, response=b""):
        super().__init__(_FakeSerial())
        self.sent = []
        self._response = response
        self._is_opened = True

    def _do_open(self):
        self._is_opened = True

    def _do_close(self):
        return True

    def _send(self, request):
        self.sent.append(request)

    def _recv(self, expected_length=-1):
        return self._response


class ScriptedTcpMaster(TcpMaster):
    def __init__(self, response=b""):
        super().__init__("127.0.0.1", 502)
        self.sent = []
        self._response = response
        self._is_opened = True

    def _do_open(self):
        self._is_opened = True

    def _do_close(self):
        return True

    def _send(self, request):
        self.sent.append(request)

    def _recv(self, expected_length=-1):
        return self._response
