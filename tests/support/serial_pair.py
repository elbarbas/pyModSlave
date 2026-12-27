"""Paired in-memory serial endpoints."""
import threading, time


class SerialEndpoint:
    def __init__(self, peer=None):
        self.name = "fake"
        self.is_open = True
        self.baudrate = 9600
        self.timeout = 1.0
        self.inter_byte_timeout = 0.0
        self._buf = bytearray()
        self._cond = threading.Condition()
        self._peer = peer
        if peer is not None:
            peer._peer = self

    def open(self): self.is_open = True
    def close(self): self.is_open = False
    def write(self, data):
        if self._peer is None: return len(data)
        with self._peer._cond:
            self._peer._buf.extend(data)
            self._peer._cond.notify_all()
        return len(data)
    def read(self, size=1):
        deadline = time.time() + self.timeout if self.timeout else None
        with self._cond:
            while len(self._buf) == 0:
                if deadline is None:
                    self._cond.wait()
                else:
                    rem = deadline - time.time()
                    if rem <= 0:
                        return b""
                    self._cond.wait(rem)
            n = min(size, len(self._buf))
            data = bytes(self._buf[:n])
            del self._buf[:n]
            return data
    def flush(self): pass
    def in_waiting(self):
        with self._cond: return len(self._buf)
    def reset_input_buffer(self):
        with self._cond: self._buf.clear()
    def reset_output_buffer(self): pass
    def cancel_read(self):
        with self._cond: self._cond.notify_all()


def make_pair():
    a = SerialEndpoint()
    b = SerialEndpoint(peer=a)
    a._peer = b
    return a, b
