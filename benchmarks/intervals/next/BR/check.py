"""Run python3 -B check.py path/to/interval.py with the reviewed reference."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("inspected opaque data")

    __setattr__ = __bool__ = __eq__ = __lt__ = __repr__ = forbidden


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    elif type(expected) is Opaque:
        exact(actual.value, expected.value)
    else:
        assert actual == expected


def mixed(base, n, w, states):
    rng = Random(1)
    items = tuple(Opaque(i % 7 - 3) for i in range(n))
    unit = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        path = []
        for i, token in enumerate(piece, offset):
            path.append((state, state == 0, i, token.value))
            state = (3 * state + token.value + 2 * i + 1) % states
        return state, Opaque(tuple(path))

    def join(a, b):
        return Opaque(a.value + b.value)

    view = make(base, items, scan, join, unit, width=w, states=states)
    independent = make(base, items, scan, join, unit, width=w, states=states)
    values = list(items)
    saved = []

    def verify(pair, places, start):
        state = start
        path = []
        for index in places:
            value = values[index].value
            path.append((state, not state, index, value))
            state = (state * 3 + value + index + index + 1) % states
        expected = (state, Opaque(tuple(path)))
        exact(pair, expected)
        if not path:
            assert pair[1] is unit
        if len(saved) < 8:
            saved.append((pair, expected))

    def query(lo, hi, state):
        verify(view.query(lo, hi, state), range(lo, hi), state)

    def edit(changes):
        assert view.replace(changes) is None
        for pos, item in changes:
            values[pos] = item

    query(0, 0, states - 1)
    query(0, n, 0)
    edit(())
    if n:
        edit(((0, Opaque(8)), (0, Opaque(-4))))
        query(0, n, 0)
        query(0, n, 0)
        for i in range(1, min(25, n)):
            query(i, n, 0)
            query(0, n - i, 0)
            query(i, n - i if n >= 2 * i else i, 0)
        edit(((n - 1, Opaque(12)),))
        query(0, n, 0)
        edit(((0, Opaque(42)),))
        edit(((0, values[0]), (0, Opaque(43))))
        query(0, n, 0)
        for step in range(100):
            state = rng.randrange(states)
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            query(lo, hi, state)
            query(lo, hi, state)
            pos, count = rng.randrange(n), rng.randrange(50)
            verify(view.repeat(pos, count, state), (pos,) * count, state)
            if step % 8 == 1:
                edit(((pos, Opaque(-7)), (rng.randrange(n), Opaque(3)),
                      (pos, Opaque(9))))
                verify(view.repeat(pos, count, state), (pos,) * count, state)
                query(0, n, state)
            if step % 31 == 0:
                edit(tuple((i, Opaque(-i)) for i in range(0, n, 2)))
            if step % 23 == 0:
                assert view.clear() is None
                query(0, n, state)
        exact(independent.query(0, n), scan(items, 0, 0))
    assert view.clear() is None
    query(0, n, 0)
    for pair, expected in saved:
        exact(pair, expected)


def large_repeats(base):
    def scan(piece, offset, state):
        total = 0
        for i, value in enumerate(piece, offset):
            total += (state + 1) * value + i
            state = (state + 1) % 5
        return state, total

    view = make(base, (0, 7), scan, add, 0, states=5)
    for value in (7, -11, 0):
        assert view.replace(((1, 999), (1, value))) is None
        for count in (0, 1, 3, 64, (1 << 63) - 1, 1 << 62, 1000000000000):
            for state in range(5):
                cycles, tail = divmod(count, 5)
                weight = 15 * cycles + sum((state + j) % 5 + 1 for j in range(tail))
                exact(view.repeat(1, count, state),
                      ((state + count) % 5, value * weight + count))
        assert view.clear() is None


def rollover(base):
    items = tuple(range(8193))

    def scan(piece, offset, state):
        return state, sum(piece)

    view = make(base, items, scan, add, 0, width=64)
    for i in range(4096):
        exact(view.query(i, i + 4097), (0, 4097 * (2048 + i)))
    exact(view.query(5, 4102), (0, 4097 * (2048 + 5)))
    count = (1 << 63) - 1
    for i in range(150):
        exact(view.repeat(i, count), (0, i * count))
    exact(view.repeat(1, count), (0, count))


def traffic(base, batches, use_candidate):
    # The callbacks report invocations without using counts in their answers.
    scans = visits = joins = 0

    def scan(piece, offset, state):
        nonlocal scans, visits
        scans += 1
        visits += len(piece)
        return state, min(piece)

    def join(a, b):
        nonlocal joins
        joins += 1
        return min(a, b)

    rng = Random(2)
    items = tuple(rng.randrange(1000) for _ in range(256))
    args = (items, scan, join, 1000)
    view = make(base, *args) if use_candidate else base(*args)
    totals = []
    for queries in batches:
        for lo, hi in queries:
            exact(view.query(lo, hi), (0, min(items[lo:hi])))
        totals.append((scans, visits, joins))
        scans = visits = joins = 0
    return totals


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for n, w in ((0, 1), (1, 3), (43, 60), (139, 7), (257, 1), (321, 32)):
        for states in (1, 7):
            mixed(base, n, w, states)
    large_repeats(base)
    rollover(base)
    left, right = range(80, 112), range(144, 176)
    opening = [(left[0], j) for j in right] + [(i, right[0]) for i in left[1:]]
    fresh = [(i, j) for i in left[1:] for j in right[1:]]
    distinct = list(zip(left, right))
    misleading = opening[:2] + distinct[2:]
    for name, phases in (("crossed", (opening, fresh, opening + fresh)),
                         ("distinct", (distinct,)), ("misleading", (misleading,))):
        print(name, list(map(len, phases)), "queries, (scans, items, joins)")
        print("original", traffic(base, phases, False))
        print("candidate", traffic(base, phases, True))
    print("All interval checks passed")


if __name__ == "__main__":
    main(argv[1])
