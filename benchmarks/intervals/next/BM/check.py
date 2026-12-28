"""Differential checks and logical callback counts for an editable scanner."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value observed")

    __eq__ = __lt__ = __bool__ = __repr__ = __setattr__ = forbidden


def compose(left, right):
    # Affine maps in encounter order.
    a, b = left.value
    c, d = right.value
    return Box((a*c % 101, (b*c + d) % 101))


def exercise(base, seed, n, width, states):
    rng = Random(seed)
    data = [Box(rng.randrange(10)) for _ in range(n)]
    unit = Box((1, 0))
    assert compose(Box((2, 0)), Box((1, 3))).value == (2, 3)
    assert compose(Box((1, 3)), Box((2, 0))).value == (2, 6)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        a, b = 1, 0
        for pos, item in enumerate(piece, offset):
            x = item.value
            scale = 1 + (state + x) % 6
            a, b = a*scale % 101, (b*scale + pos + 3*x + state) % 101
            state = (state * 3 + pos + x) % states
        return state, Box((a, b))

    args = (tuple(data), scan, compose, unit)
    options = dict(width=width, states=states)
    engines = (base(*args, **options), make(base, *args, **options))
    saved = []

    def probe(lo, end, state, repeat=False):
        if repeat:
            q, value = state, unit
            for _ in range(end):
                q, v = scan((data[lo],), lo, q)
                value = compose(value, v)
        elif lo == end:
            q, value = state, unit
        else:
            q, value = scan(tuple(data[lo:end]), lo, state)
        for engine in engines:
            got = engine.repeat(lo, end, state) if repeat else engine.query(lo, end, state)
            assert type(got) is tuple and len(got) == 2 and type(got[0]) is int
            assert type(got[1]) is Box and (got[0], got[1].value) == (q, value.value)
            if value is unit:
                assert got[1] is unit
            saved.append((got, q, value.value))

    def edit(batch):
        for engine in engines:
            assert engine.replace(batch) is None
        for pos, value in batch:
            data[pos] = value

    edit(())
    probe(0, n, 0)
    probe(n, n, states - 1)
    if n:
        for s in range(min(21, states)):
            probe(0, n, s)
        for lo in range(min(n, 15)):
            for hi in range(lo, min(n, lo + 15) + 1):
                probe(lo, hi, lo % states)
        for count in (0, 1, 2, 3, 12, 13, 14, 15, 15, 33, 64, 65):
            probe(n - 1, count, states - 1, True)
        edit(((n - 1, Box(9)), (n - 1, Box(2)), (0, data[0])))
        probe(n - 1, 15, states - 1, True)
        for i in range(140):
            if i in (57, 108):
                for engine in engines:
                    assert engine.clear() is None
            if i % 19 == 0:
                edit(tuple((p, Box(rng.randrange(20))) for p in range(0, n, width)))
            elif i % 7 == 0:
                edit(tuple((rng.randrange(n), Box(rng.randrange(20))) for _ in range(3)))
            s = rng.randrange(states)
            if i % 3 == 0:
                probe(0, n, s)
            elif i % 3 == 1:
                lo = rng.randrange(n)
                probe(lo, rng.randrange(lo, n + 1), s)
            else:
                probe(rng.randrange(n), rng.randrange(70), s, True)
    del engines, args
    for answer, q, value in saved:
        assert answer[0] == q and answer[1].value == value


def additional(base):
    # None is a valid contribution. Neither its truth value nor its identity
    # can signal a missing result.
    def scan(rows, pos, s):
        return (s + sum(rows)) % 3, None

    huge = (1 << 63) - 1
    view = make(base, (1, 2, 1), scan, lambda a, b: None, None, width=1, states=3)
    assert view.repeat(1, huge, 1) == ((1 + 2*huge) % 3, None)
    assert view.query(0, 3) == (1, None)
    view.replace(((1, 0), (1, 1)))
    assert view.repeat(1, huge, 1) == ((1 + huge) % 3, None)
    assert view.query(0, 3) == (0, None)

    # Repeatedly alternate two independent instances and overflow small banks.
    def step(rows, pos, s):
        return (s + sum(rows)) % 257, sum(rows)

    args = (base, tuple(range(36)), step, int.__add__, 0)
    a = make(*args, width=3, states=257)
    b = make(*args, width=3, states=257)
    a.replace(((0, 50),))
    for i in range(36):
        for engine, value in ((a, 50 if i == 0 else i), (b, i)):
            assert engine.repeat(i, 9, 250) == ((250 + 9*value) % 257, 9*value)
    for count in range(1, 170):
        assert a.repeat(0, count) == (count*50 % 257, count*50)
    assert b.query(0, 36) == (630 % 257, 630)


def counts(base, candidate, pattern):
    # Diagnostics only. Counters never affect callback values.
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += 1
        work[1] += len(piece)
        return state, sum(piece)

    def join(a, b):
        work[2] += 1
        return a + b

    args = ((1,) * 128, scan, join, 0)
    options = dict(width=8 if pattern in ("whole", "pairs") else 64,
                   states=4 if pattern == "growing" else 1)
    view = make(base, *args, **options) if candidate else base(*args, **options)
    if pattern == "growing":
        for start in (0, 61):
            for length in range(1, 49):
                view.replace(((start + length - 1, 2),))
                for state in range(4):
                    assert view.query(start, start + length, state) == (state, 2*length)
    elif pattern == "repeat":
        count = (1 << 63) - 1
        for _ in range(32):
            assert view.repeat(0, count) == (0, count)
    elif pattern == "pairs":
        windows = [(a, b) for a in range(1, 21) for b in range(100, 120)]
        Random(1).shuffle(windows)
        for a, b in windows:
            assert view.query(a, b) == (0, b - a)
    else:
        for _ in range(8):
            assert view.query(0, 128) == (0, 128)
    return tuple(work)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for shape in ((0, 4, 1), (1, 2, 5), (11, 1, 1), (53, 4, 3),
                      (45, 7, 16), (67, 5, 17), (41, 2, 257)):
            exercise(base, seed, *shape)
    additional(base)
    for pattern in ("growing", "pairs", "repeat", "whole"):
        print(pattern, counts(base, False, pattern), counts(base, True, pattern))
    print("Differential checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
