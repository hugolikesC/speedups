"""Black-box conformance checks for make(scan, merge)."""

import gc
from itertools import product
from random import Random
import sys
from weakref import ref


class _Owner:
    __slots__ = ("mode", "__weakref__")

    def __init__(self, mode):
        self.mode = mode


def _opaque(*args):
    raise AssertionError("operation on an opaque object")


class _Box:
    __slots__ = ("owner", "payload")
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = _opaque
    __getattribute__ = __setattr__ = __delattr__ = _opaque

    def __init__(self, owner, data):
        object.__setattr__(self, "owner", owner)
        object.__setattr__(self, "payload", data)


def _encode(mode, data):
    if mode == "empty" and not data:
        return None
    if mode == "nul":
        # Each nonempty zero run represents one NUL, including across cuts.
        while b"\x00\x00" in data:
            data = data.replace(b"\x00\x00", b"\x00")
        if data == b"\x00":
            return None
    if mode == "stop" and b"\xff" in data:
        return None
    return data


def _pack(owner, data):
    word = _encode(owner.mode, data)
    return None if word is None else _Box(owner, word)


def _read(owner, value):
    if value is None and owner.mode != "exact":
        return None
    if type(value) is not _Box or object.__getattribute__(value, "owner") is not owner:
        raise AssertionError(f"{owner.mode}: foreign or invalid summary")
    data = object.__getattribute__(value, "payload")
    if type(data) is not bytes:
        raise AssertionError("corrupted summary")
    return data


class _Callback:
    __slots__ = ("owner", "__weakref__")
    __hash__ = None
    __eq__ = __ne__ = __bool__ = _opaque

    def __init__(self, owner):
        self.owner = owner


class _Scan(_Callback):
    __slots__ = ()

    def __call__(self, data):
        if type(data) is not bytes:
            raise AssertionError("scan needs plain bytes")
        return _pack(self.owner, data)


class _Merge(_Callback):
    __slots__ = ()

    def __call__(self, left, right):
        owner = self.owner
        a, b = _read(owner, left), _read(owner, right)
        if a is None or b is None:
            if owner.mode == "stop":
                return None
            word = b"" if owner.mode == "empty" else b"\x00"
            if a is None:
                a = word
            if b is None:
                b = word
        return _pack(owner, a + b)


def _dead(handle, label):
    if handle() is not None:
        raise AssertionError(f"{label} survived teardown with cyclic GC disabled")


class _Client:
    def __init__(self, make, mode, counts, strict):
        self.counts = counts
        self.mode = mode
        self.owner = _Owner(mode)
        scan, merge = _Scan(self.owner), _Merge(self.owner)
        self.engine = make(scan, merge)
        self.last = None
        self.saved = []
        self.handles = []
        if strict:
            self.handles = [(ref(scan), "scan"), (ref(merge), "merge")]
            try:
                self.handles.append((ref(self.engine), "engine"))
            except TypeError:  # slotted engines need not support weak references
                pass
        counts["engines"] += 1

    def verify(self, record):
        index, data, answer = record
        if _read(self.owner, answer) != _encode(self.mode, data):
            raise AssertionError(f"{self.mode}: wrong answer for call {index}, {len(data)} bytes")

    def apply(self, data, save=False):
        # Keep the reference bytes separate from the engine's snapshot.
        answer = self.engine.apply(memoryview(data).tobytes())
        self.counts["snapshots"] += 1
        self.counts["input_bytes"] += len(data)
        record = self.counts["snapshots"], data, answer
        self.verify(record)
        if self.last is not None:
            self.verify(self.last)
        self.last = record
        if save:
            self.saved.append(record)

    def verify_saved(self):
        self.verify(self.last)
        for record in self.saved:
            self.verify(record)

    def retire(self):
        del self.engine
        for handle, kind in self.handles:
            _dead(handle, f"{self.mode} {kind}")
        self.verify_saved()

    def finish(self):
        self.verify_saved()
        self.counts["saved"] += len(self.saved)
        if self.handles:
            marker = ref(self.owner)
            del self.owner, self.last, self.saved
            _dead(marker, f"{self.mode} summary owner")
            self.counts["release_checks"] += 1


def _interleave(exact, empty, nul, stop):
    block = b"\x00" * 8192
    pattern = bytes(range(255)) * 257
    runs = (block, block + b"\xff", block * 2, block + b"\xff" + block,
            b"\xff" + block, block[1:], block + b"\x01" + block,
            pattern, pattern[:32768] + b"\xff" + pattern[32768:], pattern + b"!!")
    words = (b"", b"\x00", b"\xff", b"\x00\x00", b"ab", b"ba", b"", bytes(range(256)))
    stop.apply(runs[3], True)
    for i, data in enumerate(words + runs):
        exact.apply(data, True)
        empty.apply(data, True)
        nul.apply(data, True)
        stop.apply(data, True)
        empty.apply(words[i % len(words)])
        exact.apply(data)
        stop.apply(block)
        nul.apply(b"\x00")
    empty.apply(block)
    empty.retire()
    nul.apply(block + b"\x00")
    stop.apply(b"\xff")
    nul.retire()
    exact.apply(runs[3])
    stop.apply(runs[3])
    stop.apply(block)
    stop.retire()


def _boundaries(client):
    for n in range(256):
        client.apply(bytes([n]))
    for size in range(2, 6):
        for word in product((0, 128, 255), repeat=size):
            client.apply(bytes(word))
    tile = bytes(range(256))
    stripe = tile * 256 + b"!"
    for power in range(3, 17):
        size = 1 << power
        for length in (size - 1, size, size + 1, size):
            client.apply(stripe[:length])
    # Repeated blocks, swapped interiors and reversion with identical ends.
    a, b = tile * 16, tile[::-1] * 16
    for middle in (a + b, b + a, a + a, b + b, a + b, b"", b + a):
        client.apply(a + middle + b, True)
    client.apply(b"")


def _edits(client, seed):
    rng = Random(seed)
    blob = bytes(int(rng.random() * 256) for _ in range(65536))
    base = blob[:16385]
    client.apply(base, True)
    for pos in (0, 1, 63, 64, 255, 256, 1023, 1024, 4095, 4096, 8192, 16383, 16384):
        client.apply(base[:pos] + bytes([base[pos] ^ 255]) + base[pos + 1:])
        client.apply(base)
    data = base
    for i in range(48):
        start = int(rng.random() * len(data))
        width = (1, 3, 64, 257, 1025, 4096)[i % 6]
        patch = blob[16385 + i:16385 + i + width]
        remove = (0, width, width, width // 2)[i % 4]
        if i % 4 == 2:
            patch = b""
        data = data[:start] + patch + data[start + remove:]
        client.apply(data, i % 16 == 0)
    large = blob * 3
    for data in (large, large[1:], b"?" + large, large, large[::-1], blob, b"", base):
        client.apply(data, data is large)


def exercise(make) -> dict[str, int]:
    """Raise on a failed check. Return coverage counts for a passing factory."""
    strict = (sys.implementation.name == "cpython"
              and "t" not in getattr(sys, "abiflags", "")
              and "free-threading" not in sys.version)
    counts = dict(engines=0, snapshots=0, input_bytes=0, saved=0, release_checks=0)
    enabled = gc.isenabled()
    if strict:
        gc.disable()
    try:
        clients = [_Client(make, mode, counts, strict)
                   for mode in ("exact", "empty", "nul", "stop")]
        _interleave(*clients)
        exact = clients[0]
        _boundaries(exact)
        for seed in (1, 2):
            _edits(exact, seed)
        exact.retire()
        for client in clients:
            client.finish()
        return counts
    finally:
        if strict and enabled:
            gc.enable()
