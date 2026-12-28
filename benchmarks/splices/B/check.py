"""Offline differential, callback-count and ownership checks."""

from dataclasses import dataclass
import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys
import weakref


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _Packed:
    size: int
    bits: int
    __hash__ = None

    def _forbid(self, *args):
        raise AssertionError("engine inspected an opaque summary")

    __bool__ = __eq__ = __repr__ = __iter__ = __getitem__ = _forbid


@dataclass(slots=True)
class _Codec:
    """Unhashable callback. Length preserves zero bytes at either end."""
    order: str

    def __call__(self, a, b=None):
        if b is None:
            assert type(a) is bytes
            return _Packed(len(a), int.from_bytes(a, self.order))
        assert type(a) is type(b) is _Packed
        if self.order == "little":
            a, b = b, a
        return _Packed(a.size + b.size, (a.bits << (8 * b.size)) | b.bits)


def verify(make):
    """Compare every byte exactly under two opposite concatenation rules."""
    rng = Random(1)
    initial = bytes(range(256)) * 97 + b"\x00"
    docs = [initial, initial]
    codecs = [_Codec("big"), _Codec("little")]
    engines = [make(initial, c, c) for c in codecs]
    expected = [c(initial) for c in codecs]
    saved = []

    def check(reply, want):
        assert type(reply) is _Packed
        assert reply.size == want.size and reply.bits == want.bits

    def remember(i, reply):
        check(reply, expected[i])
        saved.append((reply, expected[i]))

    for i in range(2):
        remember(i, engines[i].value())
    for step in range(240):
        i = step % 2
        doc = docs[i]
        n = len(doc)
        phase = (step // 2 + 9 * i) % 24
        start = rng.randrange(n + 1)
        stop = min(n, start + rng.choice((0, 1, rng.randrange(4097))))
        if phase == 0:
            start, stop, data = 0, n, b""
        elif phase == 1:
            data = b"\x00" + rng.randbytes(rng.randrange(8192, 65537)) + b"\x00"
        elif phase == 2:
            start, stop, data = 1, n - 1, doc[1:-1]
        elif phase == 3:
            start, stop, data = n, n, bytes(range(256))
        elif phase == 4:
            start, stop, data = 0, 0, b"\x00\xff"
        else:
            data = rng.randbytes(rng.choice((0, 1, rng.randrange(2049))))
        docs[i] = doc[:start] + data + doc[stop:]
        expected[i] = codecs[i](docs[i])
        remember(i, engines[i].replace(start, stop, data))
        for j in (1 - i, i):
            remember(j, engines[j].value())
    for reply, want in saved:
        check(reply, want)


def nullable(make):
    def scan(data):
        assert type(data) is bytes
        return data.replace(b"\0", b"") or None

    def merge(a, b):
        return (a or b"") + (b or b"") or None

    doc = b""
    e = make(doc, scan, merge)
    assert e.value() is None
    edits = 0

    def change(start, stop, insert):
        nonlocal doc, edits
        assert 0 <= start <= stop <= len(doc)
        doc = doc[:start] + insert + doc[stop:]
        want = scan(doc)
        answer = e.replace(start, stop, insert)
        assert type(answer) is type(want) and answer == want and e.value() == want
        edits += 1

    change(0, 0, b"")
    change(0, 0, bytes(16384))
    change(4096, 8192, b"")
    change(0, 1024, b"")
    change(0, 0, b"\0")
    for start in (1023, 1024, 1025, 8191, 8192, 8193):
        change(start, start + 1, b"x")
    for i in range(36):
        change(2011 + i, 2011 + i, bytes([i % 3]))
    change(2017, 2030, doc[2017:2030])  # no-op inside pending typing
    change(2047, 2047, b"\0")
    change(len(doc), len(doc), b"\xff")
    change(0, 0, b"y")
    change(1, len(doc) - 1, bytes(65536))
    change(1, len(doc) - 1, b"")
    change(0, len(doc), b"")
    for size in (1, 512, 1535, 1, 1, 2048, 1024, 8192, 32768, 131072):
        change(len(doc), len(doc), b"\0" * size)
    change(0, len(doc), b"")
    return edits


def locality(make):
    scans = volume = merges = 0

    def scan(data):
        nonlocal scans, volume
        assert type(data) is bytes
        scans += 1
        volume += len(data)
        return data.count(b"\n")

    def merge(a, b):
        nonlocal merges
        merges += 1
        return a + b

    doc = b"".join(bytes([i]) * 4096 for i in range(16))
    full = len(doc)
    engine = make(doc, scan, merge)
    assert engine.value() == doc.count(b"\n")
    offset = len(doc) // 2 + 217
    for i in range(128):
        before = scans, volume, merges
        data = b"\n" if i % 3 else b"a"
        doc = doc[:offset] + data + doc[offset:]
        full += len(doc)
        answer = engine.replace(offset, offset, data)
        offset += 1
        assert answer == engine.value() == doc.count(b"\n")
        if i >= 2:
            assert (scans, volume, merges) == (before[0] + 1, before[1] + 1, before[2] + 2)
    result = scans, volume, merges
    unchanged = engine.replace(1, len(doc) - 1, doc[1:-1])
    assert unchanged == engine.value() == doc.count(b"\n")
    assert (scans, volume, merges) == result

    # A repeated run of identical blocks needs just one initial scan.
    scans = volume = merges = 0
    repeated = make(b"\n" * 16384, scan, merge)
    assert repeated.value() == 16384 and scans == 1
    before = scans
    answer = repeated.replace(2048, 12288, b"")
    assert answer == 6144 and scans == before

    # A complete resend with a single changed block should rescan just it.
    page = b"".join(bytes([i]) * 4096 for i in range(16))
    e = make(page, scan, merge)
    before = scans, volume
    page = page[:35123] + b"\n" + page[35124:]
    answer = e.replace(0, len(page), page)
    assert answer == page.count(b"\n")
    assert (scans, volume) == (before[0] + 1, before[1] + 4096)
    for new in (page + b"\n", b"z" + page + b"\n", b"z" + page, page):
        answer = e.replace(0, len(page), new)
        assert answer == e.value() == new.count(b"\n")
        page = new
    return (*result, full)


def long_run(make):
    """Exercise many block splits, direction changes and arbitrary None results."""
    def scan(data):
        n = len(data) % 3
        return None if n == 1 else n

    def merge(a, b):
        n = ((1 if a is None else a) + (1 if b is None else b)) % 3
        return None if n == 1 else n

    doc = b"LR"
    e = make(doc, scan, merge)
    for i in range(256):
        data = b"x" * (511 + i % 4)
        at = len(doc) - 1
        doc = doc[:at] + data + doc[at:]
        actual = e.replace(at, at, data)
        assert actual == e.value() == scan(doc)
    for i in range(128):
        at = 0 if i % 2 else len(doc) - 1024
        doc = doc[:at] + doc[at + 1024:]
        actual = e.replace(at, at + 1024, b"")
        assert actual == e.value() == scan(doc)


@dataclass(frozen=True, eq=False)
class _Payload:
    content: bytes


class _Tracking:
    __hash__ = None

    def __init__(self):
        self.marked = []

    def __call__(self, *args):
        data = args[0] if len(args) == 1 else args[0].content + args[1].content
        result = _Payload(data)
        if b"\xff" in data:
            self.marked.append(weakref.ref(result))
        return result


def release(make):
    """On CPython, disappearing last references require no cycle collection."""
    if sys.implementation.name != "cpython":
        return
    enabled = gc.isenabled()
    gc.disable()
    try:
        probe = _Tracking()
        watcher = weakref.ref(probe)
        engine = make(b"L" * 4096 + b"\xff" * 2048 + b"R" * 8192, probe, probe)
        assert any(ref() is not None for ref in probe.marked)
        engine.replace(4096, 6144, b"")
        assert all(ref() is None for ref in probe.marked)
        engine.replace(4096, 4096, b"\xff")
        engine.replace(4097, 4097, b"\xff")
        engine.replace(4098, 4098, b"\xff")
        engine.replace(0, 12291, b"replacement")
        assert all(ref() is None for ref in probe.marked)
        kept = engine.replace(11, 11, b"!")
        del engine, probe
        assert watcher() is None and kept.content == b"replacement!"
    finally:
        if enabled:
            gc.enable()


def main():
    spec = spec_from_file_location("_editable_blocks", Path(__file__).with_name("engine.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    verify(module.make)
    n = nullable(module.make)
    scans, volume, merges, full = locality(module.make)
    long_run(module.make)
    release(module.make)
    print(f"Passed 240 opaque edits, {n} nullable edits, 384 growth and shrink "
          f"operations and 128 ordered inserts.")
    print(f"Typing including setup used {scans} scans of {volume:,} bytes and "
          f"{merges} merges. Whole rescans would receive {full:,} bytes.")


if __name__ == "__main__":
    main()
