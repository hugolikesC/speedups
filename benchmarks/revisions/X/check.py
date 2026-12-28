"""Standalone functional checks for the snapshot engine."""

from random import Random

from engine import make


class _Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("summary comparison")

    __ne__ = __eq__

    def __bool__(self):
        raise AssertionError("summary truth test")


class _Op:
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn

    def __call__(self, *args):
        return self.fn(*args)


def _filtered(data):
    return data.replace(b"\x00", b"") or None


def _differential(documents):
    scan = _Op(lambda data: _Opaque((data,)))
    merge = _Op(lambda a, b: _Opaque((a[0] + b[0],)))
    one = make(scan, merge)
    two = make(_Op(_filtered), _Op(lambda a, b: (a or b"") + (b or b"") or None))
    saved = []
    for i, data in enumerate(documents):
        other = data[::-1]
        a = one.apply(data)
        b = two.apply(other)
        assert a[0] == scan(data)[0]
        assert b == _filtered(other)
        if i % 9 == 0:
            saved.append((data, a, b))

    del one, two
    for data, a, b in saved:
        assert a[0] == data
        assert b == _filtered(data[::-1])


def _examples():
    yield from (b"", b"", b"a", b"b", b"ab", b"ba", b"\x00", b"")
    for size in (4095, 4096, 4097, 8192, 65536):
        base = b"\x00" * size
        yield base
        yield bytes(bytearray(base))
        yield b"!" + base
        yield base + b"?"
        yield base * 2
        yield base
        yield base + base + b"a"
        yield base
        # Refine both sides of a cut, then change bytes across it.
        cut = 3 * size // 8
        data = base
        for at in (size - 1, size - 2, 0, cut - 1, cut, 1, size // 2):
            data = data[:at] + b"!" + data[at + 1:]
            yield data
        yield data[:cut - 1] + b"XY" + data[cut + 1:]
        yield data[:cut - 1] + b"XYZ" + data[cut + 1:]
        yield data[:cut] + data[cut + 2:]
        yield base[:size // 2]
        yield b""
    # Repetitive bytes allow several valid end alignments at once.
    for length in (24000, 23999, 22000, 13000, 24000, 5000, 3000):
        yield b"ab" * length


def _revisions(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    def noise(n):
        return bytes(pick(256) for _ in range(n))

    for _ in range(3):
        data = noise(28000 + pick(40000))
        yield data
        for i in range(64):
            if i % 15 == 0:
                yield bytes(bytearray(data))
            pos = (0, len(data), len(data) // 2, pick(len(data)))[pick(4)]
            take = pick(64) if i % 3 else 12
            add = pick(80) if i % 3 else 12
            data = data[:pos] + noise(add) + data[pos + take:]
            yield data
        yield b""


def _paths():
    # Check the callback arguments on selected branches without a timer.
    calls = []

    def scan(data):
        calls.append(data)
        return data

    engine = make(scan, lambda a, b: a + b)

    def expect(data, *pieces):
        calls.clear()
        assert engine.apply(data) == data
        assert calls == list(pieces)

    small = b"s" * 200
    expect(small, small)
    expect(small[:-1], small[:-1])
    a = b"a" * 32768
    expect(a, a)
    expect(bytes(bytearray(a)))
    expect(a + b"end", b"end")
    expect(b"start" + a + b"end", b"start")
    expect(a, a)
    # Both pairs of probe bytes match, but neither candidate flank does.
    b = a[:2] + b"B" + a[3:-3] + b"C" + a[-2:]
    expect(b, b)
    c = b"c" * len(b)
    expect(c, c)
    d = c[:-1] + b"D"
    k = 3 * len(d) // 8
    expect(d, d[:k], d[k:])
    e = d[:-1] + b"E"
    calls.clear()
    assert engine.apply(e) == e
    assert b"".join(calls) == e[k:]
    expect(e[:k])
    expect(d, d)
    expect(e, e[:k], e[k:])
    expect(e[k:])
    expect(a, a)


def main():
    _paths()
    _differential(_examples())
    for seed in (1, 2):
        _differential(_revisions(seed))
    print("ok")


if __name__ == "__main__":
    main()
