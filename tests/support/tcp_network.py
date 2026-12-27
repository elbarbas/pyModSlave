"""In-memory socket network fake (minimal)."""
import socket, threading, select as _select


class FakeSocket:
    _fileno_counter = 1000
    def __init__(self, family=socket.AF_INET, type_=socket.SOCK_STREAM):
        FakeSocket._fileno_counter += 1
        self.fileno_ = FakeSocket._fileno_counter
        self.family = family
        self.type = type_
        self._buf = bytearray()
        self._peer = None
        self._closed = False
        self.timeout = None
        self.blocking = True
        self._cond = threading.Condition()
        self._listener = False
        self._backlog = []
        self._bound = None

    def fileno(self): return self.fileno_
    def setsockopt(self, *a, **k): pass
    def bind(self, addr):
        self._bound = addr
        _NETWORK.register_listener(self, addr)
    def listen(self, backlog=5):
        self._listener = True
    def connect(self, addr):
        peer = _NETWORK.connect(self, addr)
        self._peer = peer
        peer._peer = self
    def accept(self):
        with self._cond:
            while not self._backlog:
                self._cond.wait()
            c = self._backlog.pop(0)
            return c, ("127.0.0.1", 1234)
    def send(self, data):
        if self._peer is None: return 0
        with self._peer._cond:
            self._peer._buf.extend(data)
            self._peer._cond.notify_all()
        return len(data)
    def recv(self, n, flags=0):
        with self._cond:
            while len(self._buf) == 0 and not self._closed and (self._peer is None or not self._peer._closed):
                if self.timeout:
                    self._cond.wait(self.timeout)
                    break
                else:
                    self._cond.wait(0.01)
                    break
            n = min(n, len(self._buf))
            data = bytes(self._buf[:n])
            del self._buf[:n]
            return data
    def close(self):
        self._closed = True
        if self._peer is not None:
            with self._peer._cond:
                self._peer._cond.notify_all()
    def settimeout(self, t):
        self.timeout = t
        self.blocking = t is None or t is not None
    def gettimeout(self): return self.timeout



class _Network:
    def __init__(self):
        self.listeners = {}
        self.lock = threading.Lock()
    def register_listener(self, sock, addr):
        self.listeners[addr] = sock
    def connect(self, sock, addr):
        ls = self.listeners.get(addr)
        if ls is None:
            raise ConnectionRefusedError
        client = FakeSocket()
        server_side = FakeSocket()
        ls._backlog.append(server_side)
        with ls._cond:
            ls._cond.notify_all()
        client._peer = server_side
        server_side._peer = client
        return server_side


_NETWORK = _Network()


def install(monkeypatch):
    monkeypatch.setattr("socket.socket", FakeSocket)
    # minimal select module
    class Sel:
        def select(self, rlist, wlist, xlist, timeout=None):
            return rlist, [], []
    monkeypatch.setattr("select.select", Sel().select)
