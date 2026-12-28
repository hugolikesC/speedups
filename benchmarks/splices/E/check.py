"""Differential splice checks. Run with python3 -B check.py from any directory."""

import gc
from pathlib import Path
from random import Random
import sys
from weakref import ref


def forbidden(*args, **kwargs):
    raise AssertionError("the engine inspected or mutated a summary")


class Box:
    __slots__ = ("payload",)

    def __init__(self, data):
        object.__setattr__(self, "payload", data)

    __setattr__ = __delattr__ = __repr__ = __str__ = forbidden
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden
    __iter__ = __len__ = __getitem__ = __add__ = __radd__ = forbidden


class Scan:
    __hash__ = None

    def __init__(self, discard_zero):
        self.discard_zero = discard_zero

    def __call__(self, data):
        if type(data) is not bytes:
            raise AssertionError("scan needs plain bytes")
        if self.discard_zero:
            data = data.replace(b"\0", b"")
            if not data:
                return None
        return Box(data[::-1])


class Merge:
    __hash__ = None

    def __call__(self, left, right):
        # reverse(x + y) = reverse(y) + reverse(x)
        if left is None:
            return right
        if right is None:
            return left
        return Box(right.payload + left.payload)


def verify(actual, expected):
    if type(actual) is not type(expected) or (
            expected is not None and actual.payload != expected.payload):
        raise AssertionError("mismatch against a full scan")


class Stream:
    def __init__(self, make, data, discard_zero):
        self.data = data
        self.scan, merge = Scan(discard_zero), Merge()
        self.refs = ref(self.scan), ref(merge)
        self.engine = make(data, self.scan, merge)
        self.saved = [(self.engine.value(), self.scan(data))]
        verify(*self.saved[0])

    def edit(self, start, stop, insert):
        self.data = self.data[:start] + insert + self.data[stop:]
        result = self.engine.replace(start, stop, insert)
        expected = self.scan(self.data)
        verify(result, expected)
        verify(self.engine.value(), expected)
        self.saved.append((result, expected))


def exercise(make):
    rng = Random(1)
    a = Stream(make, rng.randbytes(262149), False)
    b = Stream(make, b"", True)
    a.edit(0, 0, b"")
    b.edit(0, 0, bytes(8193))
    for i in (512, 32768, 1024, 131072, 2048, 65536, 4096, 16384, 8192):
        a.edit(i - 1, i + 1, rng.randbytes(2))
        b.edit(i % 8192, i % 8192, b"\0" if i % 8192 else b"xyz")
    a.edit(0, len(a.data), a.data)
    a.edit(0, len(a.data), a.data[:7997] + b"X" + a.data[138418:])
    a.edit(49, len(a.data) - 7, a.data[49:49000] + rng.randbytes(17011) + a.data[49000:-7])
    a.edit(1, len(a.data) - 1, b"")
    b.edit(0, len(b.data), rng.randbytes(65539))

    for step in range(240):
        stream = a if step % 2 else b
        n = len(stream.data)
        start = (0, n, rng.randrange(n + 1))[step % 3]
        stop = start if step % 5 < 2 else rng.randint(start, n)
        size = rng.choice((0, 1, 9, 255, 512, 1025, 4097))
        stream.edit(start, stop, rng.randbytes(size))

    for stream in (a, b):
        stream.edit(0, len(stream.data), b"")
        stream.edit(0, 0, b"\0")
        for result, expected in stream.saved:
            verify(result, expected)
        verify(stream.engine.value(), stream.scan(stream.data))
    return a.refs + b.refs


def check_paths(make):
    # Instrument a reduction where None absorbs every other summary.
    calls = [0, 0, 0]

    def scan(raw):
        calls[0] += 1
        calls[1] += len(raw)
        return None if b"\0" in raw else raw.count(b"!")

    def merge(left, right):
        calls[2] += 1
        return None if left is None or right is None else left + right

    n = 512 * 1024
    doc = b"." * n
    editor = make(doc, scan, merge)
    if calls != [512, n, 511] or editor.value() != 0:
        raise AssertionError("unexpected bulk build")

    def edit(start, stop, data, work):
        nonlocal doc
        doc = doc[:start] + data + doc[stop:]
        expected = scan(doc)
        calls[:] = [0, 0, 0]
        if editor.replace(start, stop, data) != expected or editor.value() != expected:
            raise AssertionError("incorrect result on a path update")
        if tuple(calls) != work:
            raise AssertionError((tuple(calls), work))

    for i in (0, n - 1, n // 2, 2047, n // 4, 1024):
        edit(i, i + 1, b"!", (1, 1024, 9))
        edit(i, i + 1, b"!", (0, 0, 0))

    # A rewrite with a tiny changed interior should keep both matching ends.
    p = n // 2 + 1
    edit(0, n, doc[:p] + b"\0" + doc[p + 1:], (1, 1024, 9))
    edit(p, p + 1, b".", (1, 1024, 9))
    edit(0, n, doc[:2048] + b"#" * 17 + doc[2048:], (1, 17, 10))
    edit(0, n + 17, doc, (0, 0, 0))
    edit(0, 0, b"!", (1, 1, 10))
    edit(len(doc), len(doc), b"!", (1, 1, 10))


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from engine import make

    check_paths(make)
    enabled = gc.isenabled()
    gc.disable()
    try:
        refs = exercise(make)
        if sys.implementation.name == "cpython" and any(r() is not None for r in refs):
            raise AssertionError("callbacks require cyclic collection or remain cached")
    finally:
        if enabled:
            gc.enable()
    print("Ordered splices, opaque summaries, saved answers, callback counts and release passed.")


if __name__ == "__main__":
    main()
