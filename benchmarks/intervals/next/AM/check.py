"""Use python3 -B check.py path/to/interval.py with a trusted reference."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Opaque and deliberately unhashable to the evaluator."""
    __slots__ = ("content",)
    __hash__ = None

    def __init__(self, content):
        object.__setattr__(self, "content", content)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __eq__ = __lt__ = __bool__ = __setattr__ = __repr__ = forbidden


def check_mixed(base, seed, width, states):
    rng = Random(seed)
    items = tuple(Box(rng.randrange(-20, 21)) for _ in range(99))
    identity = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, item in enumerate(piece, offset):
            trace.append((i, state, item.content))
            state = (2*state + item.content - i) % states
        return state, Box(tuple(trace))

    def join(a, b):
        return Box(a.content + b.content)

    args = items, scan, join, identity
    views = [make(base, *args, width=width, states=states) for _ in range(2)]
    models = [list(items), list(items)]
    saved = []

    def verify(slot, positions, start, got):
        s = start
        expected = []
        for i in positions:
            number = models[slot][i].content
            expected.append((i, s, number))
            s = (s + s + number - i) % states
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and got[0] == s
        assert type(got[1]) is Box and got[1].content == tuple(expected)
        if not expected:
            assert got[1] is identity
        if len(saved) < 24 or rng.randrange(25) == 0:
            saved.append((got, s, tuple(expected)))

    # Expansion, contraction, changing cuts, then combinations of endpoints.
    for i in range(28):
        for a, b in ((32-i, 65+i), (i, 99-i), (i, 46), (18, 71+i)):
            verify(0, range(a, b), 0, views[0].query(a, b))
    for i in range(520):
        slot = i % 2
        view, data = views[slot], models[slot]
        s = rng.randrange(states)
        n = len(data)
        if i % 113 == 0:
            assert view.clear() is None
        if i % 17 == 0:
            changes = [(rng.randrange(n), Box(rng.randrange(-5, 6)))
                       for _ in range(rng.choice((0, 1, 4, n)))]
            pos = rng.randrange(n)
            changes.extend(((pos, data[pos]), (pos, Box(i)), (pos, Box(-i))))
            assert view.replace(tuple(changes)) is None
            for pos, new in changes:
                data[pos] = new
            verify(slot, range(n), s, view.query(0, n, s))
        a, b = sorted((rng.randrange(n+1), rng.randrange(n+1)))
        verify(slot, range(a, b), s, view.query(a, b, s))
        p, times = rng.randrange(9), rng.randrange(87)
        verify(slot, (p,)*times, s, view.repeat(p, times, s))
    for view in views:
        assert view.replace(()) is None
        assert view.clear() is None
    assert all(old[0] == s and old[1].content == trace for old, s, trace in saved)


def extremes(base):
    def nothing(piece, offset, state):
        assert piece
        return 0, None

    def merge(a, b):
        assert a is None and b is None

    empty = make(base, (), nothing, merge, None)
    assert empty.query(0, 0) == (0, None)
    v = make(base, (None,)*59, nothing, merge, None, width=3)
    for i in range(31):
        assert v.query(i, 52) == v.repeat(i, 73) == (0, None)

    def single(piece, offset, s):
        total = 0
        for i, x in enumerate(piece, offset):
            total += (s + 1)*(x + i)
            s = (s + 1) % 3
        return s, total

    v = make(base, (81, 5), single, int.__add__, 0, states=3)
    for value in (5, -4, 9):
        assert v.replace(((1, 42), (1, value))) is None
        for count in (0, 1, 2, 17, 1 << 48, (1 << 63) - 1):
            cycles, part = divmod(count, 3)
            for s in range(3):
                extra = sum((s + i) % 3 + 1 for i in range(part))
                want = ((s + count) % 3, (cycles*6 + extra)*(value + 1))
                assert v.repeat(1, count, s) == v.repeat(1, count, s) == want


def counts(factory, requests):
    positions = scans = joins = 0

    def read(piece, offset, state):
        nonlocal positions, scans
        positions += len(piece)
        scans += 1
        return state, sum(piece)

    def add(a, b):
        nonlocal joins
        joins += 1
        return a + b

    index = factory(tuple(range(8192)), read, add, 0, width=64)
    for a, b in requests:
        assert index.query(a, b) == (0, (a+b-1)*(b-a)//2)
    return positions, scans, joins


def main(path):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    spec = spec_from_file_location("original", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for seed in (1, 2):
        for width, states in ((1, 1), (3, 1), (16, 1), (4, 5), (12, 6)):
            check_mixed(base, seed, width, states)
    extremes(base)
    print("case queries original and candidate (positions, scan calls, joins)")
    for name, requests in (
        ("paired", [(1100+3*i, 6801+5*j) for i in range(16) for j in range(16)]),
        ("expand", [(1800-i, 6400+i) for i in range(256)]),
        ("inward", [(1300+i, 6500-i) for i in range(256)]),
        ("disjoint", [(i, i+512) for i in range(0, 8192, 512)]),
        ("stop early", [(1, 8189), (2, 8188)]),
    ):
        print(name, len(requests), counts(base, requests),
              counts(lambda *a, **kw: make(base, *a, **kw), requests))
    print("All interval checks passed.")


if __name__ == "__main__":
    main(argv[1])
