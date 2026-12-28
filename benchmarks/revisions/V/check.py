"""Deterministic differential and structural checks. Run with Python 3.10+."""

from random import Random

from engine import make


class _Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("tested summary truth")

    def __eq__(self, other):
        raise AssertionError("compared summaries")

    __ne__ = __eq__


class _Scan:
    __hash__ = None

    def __call__(self, data):
        return _Opaque((data[::-1],))


class _Merge:
    __hash__ = None

    def __call__(self, left, right):
        return _Opaque((right[0] + left[0],))


def _even(data):
    # None represents odd parity, so it cannot be skipped in a merge.
    return True if data.count(b"\0") % 2 == 0 else None


def _parity(a, b):
    return True if a is b else None


def _check(documents):
    scan = _Scan()
    first = make(scan, _Merge())
    second = make(_even, _parity)
    saved = []
    for i, data in enumerate(documents):
        result = first.apply(bytes(bytearray(data)))
        parity = second.apply(bytes(bytearray(data)))
        assert result[0] == scan(data)[0]
        assert parity is _even(data)
        if len(data) >= 512:
            assert all(512 <= len(b) < 1536 for b, _ in first.blocks)
            assert b"".join(b for b, _ in first.blocks) == data
        if i % 7 == 0:
            saved.append((data, result, parity))
    del first, second
    for data, result, parity in saved:
        assert result[0] == scan(data)[0]
        assert parity is _even(data)


def _anchors():
    parts = [bytes([k]) * 1024 for k in range(8)]
    base = b"".join(parts)
    engine = make(_Scan(), _Merge())
    result = engine.apply(base)
    assert result[0] == base[::-1]
    old = engine.blocks
    right = engine.root[3]
    inserted = base[:4096] + b"!" * 1024 + base[4096:]
    result = engine.apply(inserted)
    assert result[0] == inserted[::-1]
    assert engine.root[3] is right

    # Both ends differ. Only the interior search can recover this island.
    shifted = b"?" * 3072 + inserted[1024:-1024] + b"%" * 512
    result = engine.apply(shifted)
    assert result[0] == shifted[::-1]
    assert all(engine.blocks[j + 2] is old[j] for j in range(1, 4))
    assert all(engine.blocks[j + 3] is old[j] for j in range(4, 7))


def _edges():
    a, b = b"a" * 1024, b"b" * 1024
    yield from (b"", b"", a, b"<" + a + b">", a + b, b"<" + a + b">" + b)
    for size in (0, 1, 511, 512, 513, 1023, 1024, 1025, 1535, 1536, 1537, 4096):
        run = bytes(size)
        yield run
        yield run
        yield run + b"\x01" + run
        yield run + run
    periodic = bytes(range(256)) * 128
    yield from (periodic, periodic[1:], periodic[257:] + periodic[:257],
                periodic[:1] + b"!" * 20000 + periodic[1:], periodic, b"")
    # Repeated false partial matches and many disjoint edits.
    for k in range(6):
        yield (a[:-1] + bytes([k])) * 40
        yield (a + b + a[:-1] + bytes([k])) * 15
    doc = periodic
    for i in range(80):
        at = i * 509 % len(doc)
        doc = doc[:at] + bytes([i]) + doc[at:]
        yield doc


def _random_edits(seed):
    rng = Random(seed)
    doc = rng.randbytes(24000)
    for i in range(160):
        if i % 23 == 0:
            doc = rng.randbytes(rng.randrange(35000))
        elif i % 11 == 0:
            at = rng.randrange(len(doc) + 1)
            doc = doc[at:] + doc[:at]
        elif i % 7:
            for _ in range(1 + i % 4):
                at = rng.randrange(len(doc) + 1)
                limit = 24 if i % 5 else 4800
                end = at + rng.randrange(limit)
                doc = doc[:at] + rng.randbytes(rng.randrange(limit)) + doc[end:]
        yield doc


def main():
    _anchors()
    _check(_edges())
    for seed in (1, 2):
        _check(_random_edits(seed))
    print("Checks passed.")


if __name__ == "__main__":
    main()
