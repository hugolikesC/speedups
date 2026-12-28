"""Differential tests. Pass the inspected interval.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, name, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("comparison")

    def __bool__(self):
        raise AssertionError("truth test")

    def __repr__(self):
        raise AssertionError("representation")


def trace(piece, offset, state):
    assert type(piece) is tuple and piece
    marks = []
    for i, token in enumerate(piece, offset):
        marks.append((state, i, token.value))
        state = (2 * state + i + token.value) % 11
    return state, Opaque(tuple(marks))


def append(left, right):
    return Opaque(left.value + right.value)


def compare(result, expected):
    assert type(result) is tuple and len(result) == 2
    assert type(result[0]) is int and result[0] == expected[0]
    assert type(result[1]) is Opaque and result[1].value == expected[1]


def mixed(base, seed):
    rng = Random(seed)
    saved = []
    data = [Opaque(rng.randrange(-9, 10)) for _ in range(23)]
    unit = Opaque(())
    engine = make(base, tuple(data), trace, append, unit, states=11, width=3)
    other = make(base, (Opaque(7),), trace, append, unit, states=11, width=1)
    for turn in range(160):
        state = rng.randrange(11)
        if turn % 29 == 0:
            assert engine.clear() is None
        if turn % 7 == 0:
            i = rng.randrange(len(data))
            edits = ((i, Opaque(4)), (rng.randrange(23), Opaque(-1)), (i, Opaque(9)))
            assert engine.replace(edits) is None
            for pos, value in edits:
                data[pos] = value
        index = rng.randrange(len(data))
        n = rng.randrange(45)
        if turn % 3:
            positions = [index] * n
            result = engine.repeat(index, n, state)
        else:
            lo, hi = sorted((rng.randrange(24), rng.randrange(24)))
            positions = range(lo, hi)
            result = engine.query(lo, hi, state)
        marks = []
        for i in positions:
            marks.append((state, i, data[i].value))
            state = (2 * state + i + data[i].value) % 11
        expected = (state, tuple(marks))
        compare(result, expected)
        saved.append((result, expected))
        compare(other.repeat(0, 2), (10, ((0, 0, 7), (7, 0, 7))))
    assert engine.replace(()) is None
    assert engine.clear() is None
    del engine, other
    for result, expected in saved:
        compare(result, expected)


def none_cases(base):
    def silent(piece, offset, state):
        return state, None

    for items in ((), (Opaque(3),)):
        engine = make(base, items, silent, lambda a, b: None, None)
        assert engine.query(0, 0) == (0, None)
        if items:
            for n in (0, 1, 2, 17, 257, (1 << 63) - 1):
                assert engine.repeat(0, n) == (0, None)


def graphs(base, seed):
    rng = Random(seed)
    for size in (1, 5, 17, 41):
        edges = tuple(rng.randrange(size) for _ in range(size))

        def walk(piece, pos, s):
            assert len(piece) == 1 and pos == 0
            return edges[s], Opaque((s,))

        engine = make(base, (None,), walk, append, Opaque(()), states=size)
        for _ in range(120):
            s = rng.randrange(size)
            n = rng.randrange(3 * size)
            result = engine.repeat(0, n, s)
            path = []
            for _ in range(n):
                path.append(s)
                s = edges[s]
            compare(result, (s, tuple(path)))


def compact(base):
    # A tail, a cycle of length five, and a separate fixed point. Each
    # contribution is a transformation of three labels. Order matters.
    edges = (1, 2, 3, 4, 5, 6, 7, 3, 8)
    alphabet = ((0, 2, 1), (2, 0, 1), (1, 0, 2))
    identity = (0, 1, 2)

    def compose(x, y):
        return tuple(y[i] for i in x)

    def scan(piece, offset, s):
        assert len(piece) == 1 and offset == 1
        return edges[s], Opaque(alphabet[s % 3])

    def join(a, b):
        return Opaque(compose(a.value, b.value))

    engine = make(base, (None, None), scan, join, Opaque(identity), states=len(edges))
    # Independent simultaneous squaring of the complete state map.
    layers = [tuple((e, alphabet[s % 3]) for s, e in enumerate(edges))]
    for _ in range(62):
        old = layers[-1]
        layers.append(tuple((old[e][0], compose(m, old[e][1])) for e, m in old))
    for start in (2, 8, 0, 1, 7, 3, 6, 4, 5):
        for n in ((1 << 63) - 1, 10**12 + start, 1 << 62, *range(16)):
            state, value = start, identity
            for j in range(n.bit_length()):
                if n & (1 << j):
                    state, following = layers[j][state]
                    value = compose(value, following)
            compare(engine.repeat(1, n, start), (state, value))


def churn(base):
    # Force position, exact-answer and large-product eviction. Contributions
    # include negative values and depend on both the item and its position.
    def scan(piece, pos, s):
        return s, sum(item.value - i for i, item in enumerate(piece, pos))

    items = tuple(Opaque(4 * i) for i in range(257))
    engine = make(base, items, scan, lambda x, y: x + y, 0)
    for i in range(len(items)):
        assert engine.repeat(i, 8) == (0, 24 * i)
    saved = engine.repeat(0, 13)
    assert engine.replace(((0, Opaque(2)), (0, Opaque(-9)))) is None
    rng = Random(2)
    for _ in range(300):
        n = rng.randrange(1 << 63)
        assert engine.repeat(0, n) == (0, -9 * n)
    assert engine.replace(((1, Opaque(12)),)) is None
    assert engine.repeat(0, 13) == (0, -117)
    assert engine.clear() is None
    assert engine.repeat(0, 13) == (0, -117) and saved == (0, 0)


def counts(factory, states, requests):
    costs = [0, 0]

    def scan(piece, offset, s):
        costs[0] += len(piece)
        return (s + len(piece)) % states, sum((s + i) % states for i in range(len(piece)))

    def join(a, b):
        costs[1] += 1
        return a + b

    engine = factory((None,), scan, join, 0, states=states)
    phases = []
    for phase in requests:
        costs[:] = (0, 0)
        for s, n in phase:
            end = (s + n) % states
            expectation = ((s + n) // states * (states * (states - 1) // 2)
                           + end * (end - 1) // 2 - s * (s - 1) // 2)
            result = engine.repeat(0, n, s)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == (end, expectation)
        phases.append(tuple(costs))
    return phases


def demonstrate(base):
    def build(*args, **kwargs):
        return make(base, *args, **kwargs)

    run = [(i % 17, (1 << 62) + 1234567 * i + 91) for i in range(1, 65)]
    for name, states, phases in (
        ("cycle", 17, [[(0, (1 << 63) - 1)], run, run]),
        ("growing prefixes", 257, [[(0, i) for i in range(1, 65)]]),
        ("alternating starts", 257, [[(i % 2, i) for i in range(1, 65)]]),
        ("one-off starts", 257, [[(i, 64) for i in range(64)]]),
    ):
        print(name, "requests", list(map(len, phases)))
        for source in (base, build):
            print("reference" if source is base else "candidate",
                  counts(source, states, phases))


if __name__ == "__main__":
    spec = spec_from_file_location("reference", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    for seed in (1, 2):
        mixed(module.Interval, seed)
        graphs(module.Interval, seed)
    none_cases(module.Interval)
    compact(module.Interval)
    churn(module.Interval)
    demonstrate(module.Interval)
    print("Differential checks passed.")
