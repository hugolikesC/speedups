"""Standalone differential, lifetime and callback-work checks."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys
import weakref


def _forbidden(*args):
    raise AssertionError("the editor inspected a summary")


class _Box:
    __slots__ = ("payload",)

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    __bool__ = __iter__ = __len__ = __getitem__ = __hash__ = _forbidden
    __eq__ = __ne__ = __lt__ = __add__ = __radd__ = __repr__ = _forbidden
    __setattr__ = __delattr__ = _forbidden


def _raw(value):
    # None is a real, non-identity summary.
    return b"\xff" if value is None else value.payload


class _Scan:
    __hash__ = None

    def __call__(self, data):
        assert type(data) is bytes
        return None if data == b"\xff" else _Box(data)


class _Merge:
    __hash__ = None

    def __call__(self, a, b):
        return _Scan()(_raw(a) + _raw(b))


def differential(make):
    rng = Random(1)
    scan, merge = _Scan(), _Merge()
    docs = [b"", b"L" * 1025 + b"R" * 1024, rng.randbytes(32771)]
    editors = [make(doc, scan, merge) for doc in docs]
    saved = []

    def edit(i, start, stop, data):
        doc = docs[i]
        assert 0 <= start <= stop <= len(doc)
        docs[i] = doc[:start] + data + doc[stop:]
        result = editors[i].replace(start, stop, data)
        assert _raw(result) == _raw(scan(docs[i]))
        saved.append((result, docs[i]))
        for e, expected in zip(editors, docs):
            assert _raw(e.value()) == _raw(e.value()) == expected

    for e, doc in zip(editors, docs):
        assert _raw(e.value()) == _raw(scan(doc))
    edit(0, 0, 0, b"\xff")
    edit(1, 1025, 1025, b"\xff")
    edit(1, 1027, 1028, b"X")
    edit(0, 0, 1, b"")
    # Move a one-byte window in both directions across a full leaf.
    edit(0, 0, 0, b"A" * 2048)
    edit(0, 0, 0, b"x")
    edit(0, 2049, 2049, b"y")
    edit(0, 0, 0, b"z")
    edit(0, 1, 2051, b"")
    edit(0, 0, 1, b"")
    for j in range(48):
        k = (30719, 2049, 30718, 2048)[j % 4]
        edit(2, k, k + 1, bytes([j]))
    edit(2, 1, len(docs[2]) - 1, b"\0\xff")
    for step in range(240):
        i = step % len(docs)
        n = len(docs[i])
        start = rng.randrange(n + 1)
        stop = min(n, start + rng.choice((0, 1, 7, 513, 3000)))
        if step % 13 == 0:
            start, stop = 0, n
        elif step % 5 == 0:
            start = stop = 0 if step % 2 else n
        size = rng.choice((0, 1, 63, 64, 65, 128, 511, 2048, 2049, 6000))
        edit(i, start, stop, rng.randbytes(size))
    for i in range(len(docs)):
        edit(i, 0, len(docs[i]), b"")
    editors.clear()
    assert all(_raw(reply) == doc for reply, doc in saved)
    return len(saved)


class _Counts:
    def __init__(self):
        self.scans = self.bytes = self.merges = 0

    def take(self):
        result = self.bytes, self.scans, self.merges
        self.scans = self.bytes = self.merges = 0
        return result

    def scan(self, data):
        self.scans += 1
        self.bytes += len(data)
        return len(data)

    def merge(self, a, b):
        self.merges += 1
        return a + b


def work(make, size):
    count = _Counts()
    ref = weakref.ref(count)
    data = bytes(size)
    editor = make(data, count.scan, count.merge)
    editor_ref = weakref.ref(editor)
    assert count.bytes == size
    setup = count.take()
    for i in range(1, 4):
        assert editor.replace(511, 512, bytes([i])) == size
    first = count.take()
    for i in range(4, 68):
        assert editor.replace(511, 512, bytes([i])) == editor.value() == size
    assert editor.replace(511, 512, bytes([67])) == size
    assert editor.replace(0, 0, b"") == size
    repeat = count.take()
    assert repeat == (64, 64, 128)

    for i in range(32):
        j = 0 if i % 2 else size - 1
        before = count.bytes
        assert editor.replace(j, j + 1, bytes([i + 1])) == size
        assert count.bytes - before <= 1 + 3 * 2048 + 64
    jumps = count.take()
    assert editor.replace(1, size - 1, b"") == 2
    assert editor.replace(0, 2, b"") == 0
    del editor, count
    if sys.implementation.name == "cpython":
        assert ref() is None and editor_ref() is None
    return setup, first, repeat, jumps


def main():
    if not __debug__:
        raise RuntimeError("Run check.py with assertions enabled")
    path = Path(__file__).with_name("engine.py")
    spec = spec_from_file_location("_splices_editor", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    edits = differential(module.make)
    print("Size and (bytes, scans, merges) for setup, first 3, next 64, 32 jumps")
    for size in (16384, 262144):
        print(size, *work(module.make, size))
    print(f"Verified {edits} ordered splices, retained replies and two locality checks.")


if __name__ == "__main__":
    main()
