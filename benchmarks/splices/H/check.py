"""Standalone splice differentials and callback counts. No timers."""

import gc
from pathlib import Path
from random import Random
import sys
import weakref


def _forbidden(*args, **kwargs):
    raise AssertionError("an opaque object was inspected")


class _Token:
    __slots__ = ("tag", "text", "__weakref__")

    def __init__(self, tag, text):
        object.__setattr__(self, "tag", tag)
        object.__setattr__(self, "text", text)

    __getattribute__ = __setattr__ = __delattr__ = __str__ = __repr__ = _forbidden
    __eq__ = __ne__ = __hash__ = __bool__ = __len__ = __iter__ = __getitem__ = _forbidden
    __add__ = __radd__ = __lt__ = __le__ = __gt__ = __ge__ = _forbidden


class _Codec:
    """A chosen byte string encodes as None. All others use opaque tokens."""

    __hash__ = None
    __eq__ = __bool__ = _forbidden

    def __init__(self, null, refs=None):
        self.null, self.refs, self.tag = null, refs, object()

    def decode(self, summary):
        if summary is None:
            return self.null
        assert type(summary) is _Token
        assert object.__getattribute__(summary, "tag") is self.tag
        return object.__getattribute__(summary, "text")

    def __call__(self, text):
        assert type(text) is bytes
        if text == self.null:
            return None
        token = _Token(self.tag, text)
        if self.refs is not None:
            self.refs.append(weakref.ref(token))
        return token


class _Merge:
    __hash__ = None
    __eq__ = __bool__ = _forbidden

    def __init__(self, codec):
        self.codec = codec

    def __call__(self, left, right):
        return self.codec(self.codec.decode(left) + self.codec.decode(right))


class _Trial:
    def __init__(self, make, initial, null):
        self.raw = initial
        self.op = _Codec(null)
        self.editor = make(initial, self.op, _Merge(self.op))
        self.saved = [(initial, self.editor.value())]
        self.verify()

    def edit(self, start, stop, data):
        assert 0 <= start <= stop <= len(self.raw)
        self.raw = self.raw[:start] + data + self.raw[stop:]
        reply = self.editor.replace(start, stop, data)
        expected = self.op(self.raw)
        assert self.op.decode(reply) == self.op.decode(expected)
        for _ in range(2):
            assert self.op.decode(self.editor.value()) == self.raw
        if len(self.saved) < 12:
            self.saved.append((self.raw, reply))

    def verify(self):
        for raw, reply in self.saved:
            assert self.op.decode(reply) == raw


def _boundaries(make):
    original = bytes(range(256)) * 129
    t = _Trial(make, original, b"\x00")
    for at in (0, 1, 47, 48, 49, 255, 256, 257, 4095, 4096, 4097, 8192, 32767):
        t.edit(at, at + 1, b"X")
        width = 1
        for patch in (b"\0", b"", b"\0", b"ab", b"ab", b"c"):
            t.edit(at, at + width, patch)
            width = len(patch)
        assert len(t.raw) == len(original)
    t.edit(1, len(t.raw) - 1, b"")
    t.edit(0, 2, b"\0")
    t.edit(1, 1, b"more")
    t.edit(1, 5, b"")
    t.edit(0, 1, b"")
    t.edit(0, 0, b"")
    t.edit(0, 0, original)
    for step in range(1200):
        p = len(t.raw) if step % 2 else 0
        t.edit(p, p, bytes((step % 256,)))
    t.edit(501, len(t.raw) - 501, b"inside")
    for step in range(1200):
        t.edit(501, 501, bytes((step % 256,)))
    t.edit(500, len(t.raw) - 500, original * 3)
    t.edit(4500, 4700, b"cut")
    t.edit(0, len(t.raw), b"")
    t.verify()


def _ends_and_window(make):
    # Keep updating a particular field while both ends grow. Each end
    # crosses packing boundaries before and after an outside fold.
    t = _Trial(make, b"L" * 4096 + b"\0" + b"R" * 4096, b"L" * 4096)
    p, width = 4096, 1
    for step in range(170):
        head = bytes((step, 254))
        t.edit(0, 0, head)
        p += len(head)
        t.edit(len(t.raw), len(t.raw), head[::-1])
        if step < 40 or step % 41 == 0:
            patch = b"" if step % 4 == 0 else bytes((step,))
            t.edit(p, p + width, patch)
            width = len(patch)
    t.edit(2, 3, b"moved")
    t.edit(1, len(t.raw) - 1, b"resized")
    t.verify()

    for first in (True, False):
        rest = b"L" * 8192
        t = _Trial(make, b"z" + rest if first else rest + b"z", rest)
        at = 0 if first else len(rest)
        for patch in (b"a", b"b", b""):
            t.edit(at, at + 1, patch)
        assert t.editor.value() is None
        t.edit(at, at, b"again")
        far = len(t.raw) if first else 0
        t.edit(far, far, b"far")
        cut = 3 if first else len(t.raw) - 7
        t.edit(cut, cut + 4, b"across")
        t.verify()

    # Both ends can outlive the entire original leaf and a zero-width cursor.
    t = _Trial(make, b"j", b"z")
    t.edit(0, 0, b"z")
    t.edit(2, 2, b"r")
    t.edit(1, 2, b"")
    t.edit(1, 1, b"inside")
    t.edit(0, 5, b"new")
    t.verify()


def _interleave(make):
    a = _Trial(make, b"", b"")
    b = _Trial(make, b"\x00", b"\x00")
    for seed in (1, 2):
        rng = Random(seed)
        for step in range(1200):
            t = (a, b)[rng.randrange(2)]
            n = len(t.raw)
            i = rng.randrange(n + 1)
            j = min(n, i + rng.randrange(180))
            patch = rng.randbytes(rng.randrange(180))
            mode = step % 17
            if mode == 0:
                i = j = n
            elif mode == 1:
                i = j = 0
            elif mode == 2:
                patch = t.raw[i:j]
            elif mode == 3:
                i = j = n // 2
            elif mode == 4:
                patch = b""
            elif mode == 5:
                j = rng.randrange(i, n + 1)
            if step % 89 == 11:
                patch = rng.randbytes(8193)
            t.edit(i, j, patch)
            other = b if t is a else a
            assert other.op.decode(other.editor.value()) == other.raw
    a.verify()
    b.verify()


def _release(make):
    if sys.implementation.name != "cpython":
        return
    enabled = gc.isenabled()
    gc.disable()
    try:
        refs = []
        op = _Codec(b"", refs)
        owner = weakref.ref(op)
        data = bytes(range(256)) * 72
        initial_refs = sys.getrefcount(data)
        editor = make(data, op, _Merge(op))
        reference = weakref.ref(editor)
        previous = list(refs)
        editor.replace(1, len(data) - 1, b"")
        assert all(ref() is None for ref in previous)
        editor.replace(0, 2, data)
        editor.replace(1551, 1552, b"x")
        editor.replace(1551, 1552, b"y")
        editor.replace(1551, 1552, b"")
        editor.replace(0, 0, b"front")
        editor.replace(len(data) + 4, len(data) + 4, b"back")
        assert editor.replace(0, len(data) + 8, b"") is None
        assert all(ref() is None for ref in refs)
        assert sys.getrefcount(data) == initial_refs
        editor.replace(0, 0, data)
        editor.replace(801, 804, b"abc")
        editor.replace(801, 804, b"xyz")
        del op, editor
        assert owner() is None and reference() is None
        assert all(ref() is None for ref in refs)
        assert sys.getrefcount(data) == initial_refs
    finally:
        if enabled:
            gc.enable()


class _Meter:
    def __init__(self):
        self.scans = self.volume = self.merges = 0

    def scan(self, data):
        assert type(data) is bytes
        self.scans += 1
        self.volume += len(data)
        return len(data)

    def merge(self, a, b):
        self.merges += 1
        return a + b


def _work(make, mode):
    raw = bytes(range(256)) * 256
    rng = Random(1)
    meter = _Meter()
    editor = make(raw, meter.scan, meter.merge)
    full = len(raw)
    for step in range(96):
        patch = bytes((step,))
        if mode == "field":
            i, j = 26013, 26014
        elif mode == "ends":
            i = j = len(raw) if step % 2 else 0
        elif mode == "mixed":
            i = rng.randrange(len(raw) + 1)
            j = min(len(raw), i + rng.randrange(48))
            patch = rng.randbytes(rng.randrange(48))
        else:
            i, j, patch = 0, len(raw), patch * len(raw)
        raw = raw[:i] + patch + raw[j:]
        full += len(raw)
        before = meter.volume, meter.merges
        assert editor.replace(i, j, patch) == len(raw)
        if mode == "field" and step >= 2:
            assert (meter.volume, meter.merges) == (before[0] + 1, before[1] + 2)
        if mode == "ends":
            assert (meter.volume, meter.merges) == (before[0] + 1, before[1] + 1)
        calls = meter.scans, meter.merges
        assert editor.value() == editor.value() == len(raw)
        assert calls == (meter.scans, meter.merges)
    print(mode, full, meter.volume, meter.scans, meter.merges)


def main():
    if not __debug__:
        raise RuntimeError("run this check with assertions enabled")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from engine import make

    _boundaries(make)
    _ends_and_window(make)
    _interleave(make)
    _release(make)
    print("case full_rescan_bytes scanned_bytes scans merges")
    for mode in ("field", "ends", "mixed", "whole"):
        _work(make, mode)
    print("OK")


if __name__ == "__main__":
    main()
