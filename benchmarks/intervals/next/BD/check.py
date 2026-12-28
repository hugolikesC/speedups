"""Run with the path to interval.py as the sole argument."""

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
        raise AssertionError("observation of an opaque object")

    __eq__ = __lt__ = __bool__ = __len__ = __iter__ = __repr__ = forbidden
    __setattr__ = __delattr__ = __getitem__ = forbidden


def ordered(base):
    # A sequence records every visit, including the exact global offset.
    def scan(piece, offset, state):
        out = []
        for i, x in enumerate(piece, offset):
            out.append((i, x.value, state))
        return state, Box(tuple(out))

    def join(a, b):
        return Box(a.value + b.value)

    for n, width in ((0, 1), (1, 7), (15, 1), (37, 3), (68, 4)):
        data = [Box(i % 4) for i in range(n)]
        args = tuple(data), scan, join, Box(())
        old = base(*args, width=width)
        new = make(base, *args, width=width)
        saved = []

        def check(lo, hi):
            wanted = tuple((j, data[j].value, 0) for j in range(lo, hi))
            for engine in (new, old):
                pair = engine.query(lo, hi)
                assert type(pair) is tuple and type(pair[0]) is int and pair[0] == 0
                assert type(pair[1]) is Box and pair[1].value == wanted
                saved.append((pair[1], wanted))

        check(0, n)
        for lo in range(0, n + 1, max(1, n // 18)):
            for hi in range(lo, n + 1):
                check(lo, hi)
        if n:
            for group in ((0,), (n - 1, 0, 0), (n // 2,), tuple(range(n)), ()):
                changes = tuple((p, Box(40 + i)) for i, p in enumerate(group))
                for p, value in changes:
                    data[p] = value
                assert new.replace(changes) is None and old.replace(changes) is None
                check(0, n - 1)
                check(1, n)
                check(0, n)
                check(0, n)
            assert new.clear() is None and old.clear() is None
            check(0, n)
        del old, new
        assert all(x.value == expected for x, expected in saved)


def product(a, b):
    # Apply the left affine transform first, then the right. No inverse.
    m, v = a
    n, w = b
    return m * n % 1000, (v * n + w) % 1000


def mixed(base, seed, size):
    rng = Random(seed)
    data = [Box(rng.randrange(30)) for _ in range(49)]
    unit = Box((1, 0))

    def step(s, pos, value):
        return (s * (value % 3) + pos + value) % size, (value % 7, (s + pos + value) % 1000)

    def scan(piece, offset, s):
        a = unit.value
        for pos, x in enumerate(piece, offset):
            s, v = step(s, pos, x.value)
            a = product(a, v)
        return s, Box(a)

    def join(a, b):
        return Box(product(a.value, b.value))

    args = tuple(data), scan, join, unit
    old = base(*args, width=3, states=size)
    new = make(base, *args, width=3, states=size)
    saved = []
    for i in range(260):
        s = rng.randrange(size)
        op = rng.randrange(10)
        if op < 2:
            changes = tuple((rng.randrange(len(data)), Box(rng.randrange(30)))
                            for _ in range(rng.randrange(6)))
            for p, v in changes:
                data[p] = v
            assert new.replace(changes) is None and old.replace(changes) is None
            continue
        if i % 59 == 0:
            assert new.clear() is None and old.clear() is None
        if op == 2:
            lo = rng.randrange(50)
            hi = rng.randrange(lo, 50)
            wanted = scan(tuple(data[lo:hi]), lo, s)
            a, b = new.query(lo, hi, s), old.query(lo, hi, s)
        else:
            pos = rng.randrange(6)
            count = rng.randrange(90)
            if i % 29 == 0:
                count = (1 << 63) - 1 - i
            a, b = new.repeat(pos, count, s), old.repeat(pos, count, s)
            if count < 100:
                cur, acc = s, unit.value
                for _ in range(count):
                    cur, weight = step(cur, pos, data[pos].value)
                    acc = product(acc, weight)
                wanted = cur, Box(acc)
            else:
                wanted = b
        assert type(a) is tuple and type(a[0]) is int and type(a[1]) is Box
        assert a[0] == b[0] == wanted[0] and a[1].value == b[1].value == wanted[1].value
        saved.append((a, wanted[0], wanted[1].value))
    del old, new
    assert all(p[0] == s and p[1].value == v for p, s, v in saved)


def rotations(base):
    # Every transient and rotation is checked, also when a count ends
    # before reaching the shared cycle anchor.
    successors = (1, 2, 3, 4, 2, 4, 5, 7)

    def scan(piece, offset, s):
        return successors[s], (s,)

    def join(a, b):
        return a + b

    new = make(base, (None,), scan, join, (), states=8)
    for s in (6, 0, 4, 5, 1, 3, 2, 7):
        for n in (257, *range(80)):
            cur, trail = s, []
            for _ in range(n):
                trail.append(cur)
                cur = successors[cur]
            assert new.repeat(0, n, s) == (cur, tuple(trail))

    # None is also a legal contribution and identity.
    empty = make(base, (None,) * 70, lambda x, i, s: (s, None),
                 lambda a, b: None, None, width=2)
    assert empty.repeat(23, (1 << 63) - 1) == (0, None)
    for i in range(10):
        assert empty.query(i, 60) == (0, None)


def churning(base):
    # Edit both sides of populated midpoints and compare all resulting arms.
    def scan(piece, offset, state):
        return state, tuple((offset + j, v.value) for j, v in enumerate(piece))

    def join(a, b):
        return a + b

    rng = Random(1)
    data = [Box(i) for i in range(131)]
    args = tuple(data), scan, join, ()
    view = make(base, *args, width=4)
    other = make(base, *args, width=4)
    frozen = other.query(0, 131)
    for i in range(100):
        for _ in range(8):
            lo = rng.randrange(118)
            hi = rng.randrange(lo + 13, 132)
            assert view.query(lo, hi) == scan(data[lo:hi], lo, 0)
        p = rng.randrange(131)
        data[p] = Box(-i)
        view.replace(((p, Box(91)), (p, data[p])))
        if i % 3 == 0:
            assert view.query(0, 131) == scan(data, 0, 0)
        assert view.repeat(p, 5) == (0, ((p, -i),) * 5)
    assert other.query(0, 131) == frozen == scan(args[0], 0, 0)


def prefixes(base):
    def scan(piece, offset, s):
        trace = []
        for pos, x in enumerate(piece, offset):
            trace.append((s, pos, x))
            s = (s * x + pos + 2) % 7
        return s, tuple(trace)

    rng = Random(2)
    data = [rng.randrange(4) for _ in range(83)]
    view = make(base, tuple(data), scan, lambda a, b: a + b, (), width=4, states=7)
    for turn in range(3):
        for _ in range(350):
            lo, hi, start = rng.randrange(36), rng.randrange(44, 84), rng.randrange(7)
            assert view.query(lo, hi, start) == scan(data[lo:hi], lo, start)
        data[41] = turn
        view.replace(((41, turn),))


def counts(base, candidate, scenario):
    # Observational counters only. They never affect the returned values.
    calls = [0, 0, 0]
    states = 17 if scenario == "cycles" else (2 if scenario == "stateful" else 1)

    def scan(piece, offset, state):
        calls[0] += 1
        calls[1] += len(piece)
        return (state + len(piece)) % states, sum(piece)

    def join(a, b):
        calls[2] += 1
        return a + b

    args = (1,) * 1024, scan, join, 0
    options = dict(width=16, states=states)
    view = make(base, *args, **options) if candidate else base(*args, **options)
    if scenario == "cycles":
        for s in range(states):
            n = (1 << 52) - 1
            assert view.repeat(19, n, s) == ((s + n) % states, n)
    elif scenario in ("overlap", "stateful"):
        for i in range(18):
            lo, hi = 16 * i, 1024 - 16 * (i + 1)
            assert view.query(lo, hi) == (0, hi - lo)
    elif scenario == "midpoint":
        for i in range(12):
            view.replace(((512, 2 + i),))
            for lo in (16, 0):
                assert view.query(lo, 1008) == (0, 1009 + i - lo)
    else:
        for i in range(8):
            view.replace(((i, 2),))
            assert view.query(0, 1024) == (0, 1025 + i)
    return tuple(calls)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    ordered(base)
    rotations(base)
    churning(base)
    prefixes(base)
    for seed in (1, 2):
        for size in (1, 2, 7, 65):
            mixed(base, seed, size)
    print("Differential and retention checks passed")
    print("scan calls / input positions / joins")
    for case in ("cycles", "overlap", "edits", "stateful", "midpoint"):
        print(case, "original", counts(base, False, case), "candidate", counts(base, True, case))


if __name__ == "__main__":
    main(sys.argv[1])
