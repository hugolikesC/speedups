"""Differential checks, structural invariants and callback counts."""

import gc
from pathlib import Path
from random import Random
import sys
import weakref


def forbidden(*args, **kwargs):
    raise AssertionError("inspected an opaque object")


class Token(tuple):
    """Only the application and the independent checker may look inside."""

    __slots__ = ()
    comparisons = 0
    __bool__ = __repr__ = __str__ = __hash__ = __len__ = forbidden
    __add__ = __radd__ = __iter__ = __getitem__ = __getattribute__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = forbidden

    def __eq__(self, other):
        Token.comparisons += 1
        return tuple.__eq__(self, other)

    def __ne__(self, other):
        Token.comparisons += 1
        return tuple.__ne__(self, other)


class Codec:
    __hash__ = None
    __bool__ = forbidden

    def __init__(self, tag):
        self.tag = tag

    def unpack(self, token):
        if token is None:
            return None
        assert type(token) is Token and tuple.__getitem__(token, 0) == self.tag
        return tuple.__getitem__(token, 1)

    def __call__(self, *args):
        if len(args) == 1:
            data, = args
            assert type(data) is bytes
            if self.tag and b"\0" in data:
                return None
        else:
            left, right = map(self.unpack, args)
            if left is None or right is None:
                return None
            data = left + right
        return Token((self.tag, data))


def interleaved(make):
    rng = Random(3301)
    docs = [b"order!" * 800] * 2
    codecs = [Codec(0), Codec(1)]
    engines = [make(d, f, f) for d, f in zip(docs, codecs)]
    held = []
    for i, f in enumerate(codecs):
        initial = engines[i].value()
        assert f.unpack(initial) == docs[i]
        held.append((f, initial, docs[i]))
    for step in range(120):
        for i in (0, 1):
            e, f, doc = engines[i], codecs[i], docs[i]
            n = len(doc)
            if step == 0:
                a, b, added = 1000, 1000, b"\0"
            elif step == 1:
                a, b, added = 1000, 1001, b""
            elif step % 23 == 0:
                a, b, added = 0, n, b""
            else:
                a = rng.choice((0, n, n // 2, rng.randrange(n + 1)))
                b = rng.choice((a, n, rng.randrange(a, n + 1)))
                width = rng.choice((0, 1, 255, 256, 1023, 1024, 1025, 4107, b - a))
                added = doc[a:b] if step % 9 == 0 else rng.randbytes(width)
            docs[i] = doc[:a] + added + doc[b:]
            expected = f.unpack(f(docs[i]))
            reply = e.replace(a, b, added)
            assert f.unpack(reply) == expected
            assert f.unpack(e.value()) == expected == f.unpack(e.value())
            held.append((f, reply, expected))
    engines.clear()
    del e
    assert all(f.unpack(reply) == expected for f, reply, expected in held)
    assert Token.comparisons == 0

    # None can also be the identity, here for "the first byte if present".
    first = make(b"", lambda d: d[:1] or None, lambda a, b: b if a is None else a)
    assert first.value() is None
    assert first.replace(0, 0, b"\0" + b"a" * 3072) == b"\0"
    assert first.replace(0, 1, b"") == b"a"
    assert first.replace(0, 3072, b"") is None


def scan(data):
    return len(data), data[:1], data[-1:], data.count(b"\xff\0")


def merge(left, right):
    n, first, end, count = left
    m, start, last, more = right
    return n + m, first or start, last or end, count + more + (end + start == b"\xff\0")


class Work:
    def reset(self):
        self.scanned = self.scans = self.merges = 0
        self.results = []

    def scan(self, data):
        assert type(data) is bytes
        self.scanned += len(data)
        self.scans += 1
        self.results.append(scan(data))
        return self.results[-1]

    def merge(self, left, right):
        self.merges += 1
        self.results.append(merge(left, right))
        return self.results[-1]


def inspect(node, root, module, leaves, live):
    assert not node.dirty
    live.add(id(node.summary))
    if not node.height:
        assert type(node.data) is bytes
        assert node.size == len(node.data) <= module._MAX
        assert node is root or node.size >= module._MIN
        assert node.summary == scan(node.data)
        leaves.append(node.data)
        return
    a, b = node.left, node.right
    assert node.size == a.size + b.size
    assert node.height == 1 + max(a.height, b.height) and abs(a.height - b.height) <= 1
    assert node.summary == merge(a.summary, b.summary)
    inspect(a, root, module, leaves, live)
    inspect(b, root, module, leaves, live)


def structural(module):
    rng = Random(1009)
    doc = bytes(range(256)) * 384
    work = Work()
    work.reset()
    e = module.make(doc, work.scan, work.merge)
    assert e.value() == scan(doc)
    assert (work.scanned, work.scans, work.merges) == (len(doc), 128, 127)

    def edit(start, stop, added):
        nonlocal doc
        new = doc[:start] + added + doc[stop:]
        work.reset()
        assert e.replace(start, stop, added) == scan(new)
        assert e.value() == scan(new)
        if new == doc:
            assert not work.results
        assert work.scanned <= len(added) + 2 * module._MAX
        leaves, live = [], set()
        inspect(e._root, e._root, module, leaves, live)
        assert b"".join(leaves) == new
        assert all(id(v) in live for v in work.results)  # no temporary summaries
        doc = new

    edit(13, 14, b"\xff")
    assert (work.scanned, work.scans, work.merges) == (768, 1, 7)
    edit(0, len(doc), doc)
    saved = doc
    pos = len(doc) // 2 + 37
    edit(0, len(doc), doc[:pos] + b"!" + doc[pos:])
    assert (work.scanned, work.scans, work.merges) == (769, 1, 7)
    edit(0, len(doc), saved)
    assert (work.scanned, work.scans, work.merges) == (768, 1, 7)
    edit(1536, 1536, b"a" * 768)
    assert (work.scanned, work.scans) == (768, 1)
    edit(1536, 2304, b"")
    assert work.scans == 0
    # Both retained ends can start inside a leaf. The changed middle is
    # large enough to span several leaves even after trimming both ends.
    edit(41, 18006, doc[41:5117] + b"z" * 4500 + doc[10285:18006])
    edit(5117, 9617, b"z" * 3677)
    edit(5117, 8794, b"z" * 5000)
    edit(0, e._root.left.size - 1, b"")
    edit(e._root.left.size + 1, len(doc), b"")
    edit(1, len(doc) - 1, b"")
    edit(0, len(doc), b"")
    edit(0, 0, b"")
    for n in (1, 255, 256, 1024, 1025, 1536, 1537, 16385):
        edit(0, len(doc), rng.randbytes(n))
    for j in range(128):
        n = len(doc)
        seam = e._root.left.size if e._root.height else n // 2
        pos = (0, n, seam, n // 2)[j % 4]
        edit(pos, pos, rng.randbytes((1, 256, 769, 1025, 1551)[j % 5]))
        if j % 3 == 0:
            a, b = max(0, pos - 1), min(len(doc), pos + 1100)
            edit(a, b, rng.randbytes(b - a))
        if j % 5 == 0:
            edit(max(0, seam - 701), min(len(doc), seam + 1139), b"z")


class Seen:
    def __init__(self):
        self.marked = []

    def __call__(self, *args):
        result = frozenset(args[0]) if len(args) == 1 else args[0] | args[1]
        if 255 in result:
            self.marked.append(weakref.ref(result))
        return result


def lifetime(make):
    # The deleted region and its ancestors are the only owners of marked summaries.
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        f = Seen()
        doc = b"l" * 3000 + b"\xff" * 10000 + b"r" * 4000
        payload = b"l" * 3000 + b"z" * 4999 + b"\xff" + b"r" * 4000

        def counts():
            return sys.getrefcount(doc), sys.getrefcount(payload)

        before = counts()
        e = make(doc, f, f)
        refs = weakref.ref(e), weakref.ref(f)
        assert e.replace(0, len(doc), payload) == frozenset(payload)
        assert counts() == before
        assert f.marked
        assert e.replace(3000, 8000, b"") == frozenset(b"lr")
        assert all(ref() is None for ref in f.marked)
        del e, f
        assert all(ref() is None for ref in refs)
    finally:
        if was_enabled:
            gc.enable()


def main():
    if not __debug__:
        raise RuntimeError("enable assertions for these checks")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import engine
    interleaved(engine.make)
    structural(engine)
    if sys.implementation.name == "cpython":
        lifetime(engine.make)
    print("PASS  ordered rescans, opaque summaries, edits, balance and callback counts")


if __name__ == "__main__":
    main()
