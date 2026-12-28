"""Small differential checks and callback work counts. Supply interval.py."""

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
        raise AssertionError("opaque value inspected")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def trace_test(base, states, width, seed):
    rng = Random(seed)
    n = 541
    initial = tuple(Box(rng.randrange(20)) for _ in range(n))
    data = list(initial)
    unit = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        out = []
        for i, x in enumerate(piece, offset):
            out.append((i, x.value, state))
            state = (state * 3 + x.value - i) % states
        return state, Box(tuple(out))

    def join(a, b):
        return Box(a.value + b.value)

    ref = base(initial, scan, join, unit, width=width, states=states)
    alt = make(base, initial, scan, join, unit, width=width, states=states)
    saved = []

    def call(kind, args, indices):
        want = getattr(ref, kind)(*args)
        got = getattr(alt, kind)(*args)
        state = args[-1]
        records = []
        for i in indices:
            value = data[i].value
            records.append((i, value, state))
            state = (3 * state + value - i) % states
        expected = state, tuple(records)
        for pair in (want, got):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and type(pair[1]) is Box
            assert (pair[0], pair[1].value) == expected
            if not records:
                assert pair[1] is unit
        if len(saved) < 20:
            saved.append((got, expected))

    def query(lo, hi):
        call("query", (lo, hi, rng.randrange(states)), range(lo, hi))

    def edit(batch):
        assert ref.replace(batch) is alt.replace(batch) is None
        for pos, value in batch:
            data[pos] = value

    query(n, n)
    query(0, n)
    edit(())
    for turn in range(6):
        for _ in range(65):
            lo = rng.randrange(n + 1)
            hi = rng.randrange(lo, n + 1)
            query(lo, hi)
        for count in (0, 1, 2, 15, 32, 39):
            call("repeat", (17, count, rng.randrange(states)), [17] * count)
        query(0, n)
        edit(((17, Box(3)), (n - 1, Box(6)), (17, Box(10 + turn))))
        call("repeat", (17, 17, 0), [17] * 17)
        query(0, n)
        edit(((turn, Box(8)),))
        edit(((2 * turn, Box(18)),))
        query(0, n)
        if turn == 2:
            edit(tuple((i, Box(1)) for i in reversed(range(n))))
            query(0, n)
            assert alt.clear() is ref.clear() is None
    del alt, ref
    for pair, expected in saved:
        assert (pair[0], pair[1].value) == expected


def powers(base):
    # Contributions are ordered reflections and translations on a line.
    def join(a, b):
        return b[0] * a[0], b[0] * a[1] + b[1]

    def scan(piece, offset, state):
        value = (1, 0)
        for i, item in enumerate(piece, offset):
            term = (1 if state % 3 else -1, item - 2 * i + state)
            value = join(value, term)
            state = (state + i + item) % 7
        return state, value

    data = tuple(range(140))
    ref = base(data, scan, join, (1, 0), states=7)
    alt = make(base, data, scan, join, (1, 0), states=7)
    for i in range(len(data)):
        assert ref.repeat(i, 5, 1) == alt.repeat(i, 5, 1)
    for edits in ((), ((5, 11), (1, -123), (5, 17)), ((5, 2),)):
        ref.replace(edits)
        alt.replace(edits)
        for n in (2**63 - 1, 2**62, 10**15 + 43, 0, 1, 66):
            for s in range(7):
                assert alt.repeat(5, n, s) == ref.repeat(5, n, s)
    # A legal contribution may itself be None.
    def none_scan(piece, offset, state):
        return state, None

    empty = make(base, (), none_scan, lambda a, b: None, None)
    assert empty.query(0, 0) == (0, None)
    null = make(base, data, none_scan, lambda a, b: None, None)
    for i in range(60):
        assert null.query(i, i + 80) == (0, None)
    assert null.repeat(13, 2**63 - 1) == (0, None)


def moving_ends(base):
    # Force cold cuts, distinct fringes, and eviction in a single row.
    # Composition of affine maps is ordered and has a compact result.
    def join(a, b):
        return a[0] * b[0], a[1] * b[0] + b[1]

    def scan(piece, offset, state):
        sign, value = 1, 0
        for i, x in enumerate(piece, offset):
            if x:
                sign, value = -sign, -value
            value += i
        return state, (sign, value)

    data = tuple(int(i % 3 == 0) for i in range(781))
    engine = make(base, data, scan, join, (1, 0))
    for i in range(1200):
        lo = (i * 13) % 456
        hi = 513 + i % 268
        assert engine.query(lo, hi) == scan(data[lo:hi], lo, 0)
    # Endpoints one position from a cut on either side.
    for cut in (128, 256, 512):
        for left, right in ((1, 66), (83, 1), (32, 51), (53, 32), (29, 19)):
            lo, hi = cut - left, cut + right
            assert engine.query(lo, hi) == scan(data[lo:hi], lo, 0)


def count_work(base, n, requests, states=1):
    data = tuple(range(n)) if states == 1 else tuple(i % states for i in range(n))
    stats = []
    for original in (True, False):
        scans = positions = joins = 0

        def scan(piece, offset, state):
            nonlocal scans, positions
            scans += 1
            positions += len(piece)
            if states == 1:
                return state, sum(piece)
            drops = 0
            for value in piece:
                drops += value < state
                state = value
            return state, drops

        def join(a, b):
            nonlocal joins
            joins += 1
            return a + b

        factory = base if original else lambda *a, **kw: make(base, *a, **kw)
        view = factory(data, scan, join, 0, states=states)
        for lo, hi in requests:
            state = (hi - lo) % states
            if states == 1:
                expected = 0, (hi - lo) * (hi + lo - 1) // 2
            else:
                drops = (hi - 1) // states - lo // states + int(data[lo] < state)
                expected = data[hi - 1], drops
            assert view.query(lo, hi, state) == expected
        stats.append((scans, positions, joins))
    return stats


def main(path):
    spec = spec_from_file_location("original_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for states, width, seed in ((1, 1, 1), (1, 128, 2), (1, 300, 1), (5, 7, 2)):
        trace_test(base, states, width, seed)
    powers(base)
    moving_ends(base)
    ends = [(i, j) for i in range(176, 192) for j in range(320, 336)]
    apart = [(i + 8, i + 56) for i in range(0, 16384, 64)]
    twice = [(i + d, i + 64 - d) for i in range(0, 8192, 64) for d in (8, 7)]
    tiny = [(i, i + 24) for i in range(8)] * 32
    print("Scans, positions, joins in original and candidate")
    for kind, n, requests in (("shared ends", 512, ends), ("disjoint", 16384, apart),
                              ("two per cut", 8192, twice), ("short repeats", 512, tiny)):
        print(kind, len(requests), count_work(base, n, requests))
    print("five states", len(ends), count_work(base, 512, ends, states=5))
    print("All comparisons passed.")


if __name__ == "__main__":
    main(sys.argv[1])
