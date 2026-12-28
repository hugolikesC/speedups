"""Supply the path to a trusted interval.py as the single argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Only the callbacks and the oracle may read the payload."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __repr__ = __bool__ = __len__ = __getitem__ = __iter__ = forbidden


def affine(base, states, n, width, seed):
    rng = Random(seed)
    raw = [Box(rng.randrange(-30, 31)) for _ in range(n)]
    identity = Box((1, 0, 0))

    # Each position translates or reflects a coordinate. Order matters.
    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        scale, shift = 1, 0
        for pos, item in enumerate(piece, offset):
            x = item.value
            sign = -1 if (x + pos + q) % 2 else 1
            scale *= sign
            shift = sign * shift + 3*x - pos + q
            q = (7*q + x - pos + 1) % states
        return q, Box((scale, shift, len(piece)))

    def join(first, second):
        a, b, n1 = first.value
        c, d, n2 = second.value
        return Box((a*c, b*c + d, n1+n2))

    args = tuple(raw), scan, join, identity
    old = base(*args, width=width, states=states)
    new = make(base, *args, width=width, states=states)
    saved = []

    def verify(method, a, b, state):
        expected = getattr(old, method)(a, b, state)
        result = getattr(new, method)(a, b, state)
        q, value = result
        assert type(result) is tuple and type(q) is int and type(value) is Box
        assert type(value.value) is tuple and all(type(z) is int for z in value.value)
        assert (q, value.value) == (expected[0], expected[1].value)
        length = b-a if method == "query" else b
        if not length:
            assert value is identity
        if length <= 200:
            # Independent evaluation at two coordinates determines the map.
            x0, x1, s = 0, 1, state
            for j in range(length):
                i = a+j if method == "query" else a
                x = raw[i].value
                if (x+i+s) & 1:
                    x0, x1 = -x0, -x1
                x0 += 3*x - i + s
                x1 += 3*x - i + s
                s = (s*7 + x-i+1) % states
            assert (q, value.value) == (s, (x1-x0, x0, length))
        saved.append((result, q, value.value))

    def edit(changes):
        assert old.replace(changes) is new.replace(changes) is None
        for i, item in changes:
            raw[i] = item

    if n < 40:
        for lo in range(n+1):
            for hi in range(lo, n+1):
                verify("query", lo, hi, (lo+hi) % states)
    for _ in range(90):
        state = rng.randrange(states)
        index = rng.randrange(n)
        count = rng.choice((0, 1, 3, 17, 73, 128, 2**50+17, 2**63-1))
        verify("repeat", index, count, state)
        verify("repeat", index, count, state)
        verify("query", 0, n, state)
        for _ in range(rng.randrange(1, 4)):
            lo, hi = sorted((rng.randrange(n+1), rng.randrange(n+1)))
            verify("query", lo, hi, state)
        if rng.randrange(9) == 0:
            assert old.clear() is new.clear() is None
        changes = tuple((rng.randrange(n), Box(rng.randrange(-12, 13)))
                        for _ in range(rng.choice((0, 1, 2, 3, n//2))))
        edit(changes)
        edit(((index, raw[index]), (index, Box(10)), (index, Box(-8))))
        verify("query", 0, n, state)
        verify("repeat", index, count, state)
    return saved


def traffic(base, factory, mode):
    # A left-biased priority fold. Count submitted scan inputs, not time.
    calls = [0, 0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        calls[1] += len(piece)
        return state, max(piece)

    def join(a, b):
        calls[2] += 1
        return a if a >= b else b

    data = tuple(range(2048, 0, -1))
    engine = factory(base, data, scan, join, -10000, width=16)
    if mode == "ranges":
        assert engine.query(0, 2032) == (0, 2048)
        assert engine.query(16, 2048) == (0, 2032)
        setup = tuple(calls)
        for i in range(1, 41):
            assert engine.query(16*i, 2048-16*i) == (0, 2048-16*i)
    elif mode == "unaligned":
        assert engine.query(3, 2029) == (0, 2045)
        assert engine.query(15, 2047) == (0, 2033)
        setup = tuple(calls)
        for i in range(1, 41):
            assert engine.query(13*i, 2048-11*i) == (0, 2048-13*i)
    elif mode == "edits":
        assert engine.query(0, 2048) == (0, 2048)
        engine.replace(((16, -1),))
        assert engine.query(0, 2048) == (0, 2048)
        setup = tuple(calls)
        for i in range(1, 41):
            engine.replace(((32*i+16, -i),))
            assert engine.query(0, 2048) == (0, 2048)
    elif mode == "runs":
        assert engine.repeat(7, 45) == (0, 2041)
        setup = tuple(calls)
        for _ in range(40):
            assert engine.repeat(7, 45) == (0, 2041)
    else:
        assert engine.query(0, 1536) == (0, 2048)
        assert engine.query(512, 2048) == (0, 1536)
        setup = tuple(calls)
    return setup, tuple(b-a for a, b in zip(setup, calls))


def main(path):
    spec = spec_from_file_location("interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    saved = []
    for seed, states, n, width in ((1, 1, 29, 1), (2, 1, 37, 5), (1, 1, 109, 8),
                                   (2, 5, 23, 2), (1, 7, 67, 6), (2, 1, 2, 20)):
        saved.extend(affine(base, states, n, width, seed))
    empty = make(base, (), lambda p, i, s: (s, None), lambda a, b: None, None)
    assert empty.query(0, 0) == (0, None)
    blank = make(base, (None,)*32, lambda p, i, s: (s, None), lambda a, b: None,
                 None, width=2)
    for i in range(12):
        assert blank.query(i, 31) == (0, None)
        assert blank.repeat(i, 2**63-1) == (0, None)
    # Independent closed form for a huge signed sum at a fixed offset.
    def totals(p, i, s):
        return (s + len(p)) % 3, sum(x - j for j, x in enumerate(p, i))
    huge = make(base, (9, 2, -7, 4, 1), totals, lambda a, b: a + b, 0, states=3)
    count = 2**63 - 1
    assert huge.repeat(2, count, 2) == ((2+count) % 3, -9*count)
    assert huge.replace(((2, 1), (2, 8))) is None
    assert huge.repeat(2, count, 2) == ((2+count) % 3, 6*count)
    assert all((pair[0], pair[1].value) == (q, v) for pair, q, v in saved)

    def original(cls, *args, **kwargs):
        return cls(*args, **kwargs)

    print("Each triple = scanner calls, submitted items, joins. Setup then next 40.")
    for mode in ("ranges", "unaligned", "edits", "runs", "stop after two ranges"):
        print(mode, "original", traffic(base, original, mode),
              "candidate", traffic(base, make, mode))
    print("Passed", len(saved), "opaque ordered replies and the additional cases.")


if __name__ == "__main__":
    main(argv[1])
