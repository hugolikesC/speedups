"""Differential checks for the trusted-input candidate."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Immutable values. Only the test callbacks and oracle open the box."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected or modified")

    __eq__ = __lt__ = __bool__ = __len__ = __iter__ = __setattr__ = forbidden


def exact(reply, expected):
    assert type(reply) is tuple and len(reply) == 2
    assert type(reply[0]) is int and reply[0] == expected[0]
    assert type(reply[1]) is Box and reply[1].value == expected[1]


def mixed(base, seed, n, width, states):
    rng = Random(seed)

    def pick(size):
        return int(rng.random() * size)

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece and type(offset) is int
        records = []
        for pos, obj in enumerate(piece, offset):
            records.append((pos, obj.value, q))
            q = (q * 3 + obj.value + pos) % states
        return q, Box(tuple(records))

    def join(left, right):
        return Box(left.value + right.value)

    items = tuple(Box(pick(17)) for _ in range(n))
    live = [obj.value for obj in items]
    identity = Box(())
    candidate = make(base, items, scan, join, identity, width=width, states=states)
    original = base(items, scan, join, identity, width=width, states=states)
    saved = []

    def compare(op, first, last, state):
        q = state
        positions = range(first, last) if op == "query" else (first,) * last
        records = []
        for index in positions:
            records.append((index, live[index], q))
            q = (3 * q + live[index] + index) % states
        expected = q, tuple(records)
        for engine in (candidate, original):
            result = getattr(engine, op)(first, last, state)
            exact(result, expected)
            if not records:
                assert result[1] is identity
            if engine is candidate and len(saved) < 16:
                saved.append((result, expected))

    compare("query", 0, n, 0)
    compare("query", n, n, states - 1)
    if n:
        compare("repeat", 0, 0, states - 1)
        compare("repeat", 0, 257, 0)
    for i in range(180):
        op = pick(12)
        if op == 0:
            assert candidate.clear() is original.clear() is None
        elif op <= 3 and n:
            edits = tuple((pick(n), Box(pick(17))) for _ in range(pick(7)))
            if i % 3 == 0:
                edits += ((0, Box(2)), (0, Box(3)), (0, Box(3)))
            if i % 7 == 0:
                edits += tuple((j, Box(pick(11))) for j in range(n))
            for j, obj in edits:
                live[j] = obj.value
            assert candidate.replace(edits) is original.replace(edits) is None
            compare("query", 0, n, pick(states))
            compare("repeat", 0, 73, pick(states))
        elif op <= 7 and n:
            compare("repeat", pick(n), pick(240), pick(states))
        else:
            lo = pick(n + 1)
            compare("query", lo, lo + pick(n - lo + 1), pick(states))
    for lo in range(n + 1):
        compare("query", lo, n, lo % states)
    del candidate, original
    for result, expected in saved:
        exact(result, expected)


def large(base, edges):
    # Keep the exact first and last three states and the path length.
    # This associative join exposes order mistakes even for huge counts.
    def scan(piece, offset, q):
        assert offset == 0 and len(piece) == 1
        return edges[q], Box((1, (q,), (q,)))

    def join(left, right):
        a, u, v = left.value
        b, x, y = right.value
        return Box((a + b, (u + x)[:3], (v + y)[-3:]))

    size = len(edges)
    args = (Box(1),), scan, join, Box((0, (), ()))
    ref = base(*args, states=size)
    engine = make(base, *args, states=size)
    for q in (0, size - 1, size // 2, 1, 2):
        for n in ((1 << 63) - 1, 1 << 41, 0, 1, 2, 31, size - 1, size, 4 * size):
            state, value = ref.repeat(0, n, q)
            exact(engine.repeat(0, n, q), (state, value.value))
    for n in range(90):
        state, value = ref.repeat(0, n)
        exact(engine.repeat(0, n), (state, value.value))


def counts(factory, states, length, starts):
    scans = joins = 0

    def scan(piece, offset, state):
        nonlocal scans
        scans += 1
        return (state + 1) % states, state + 1

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    engine = factory((0,), scan, join, 0, states=states)
    cycles, tail = divmod(length, states)
    for s in starts:
        expected = cycles * (states * (states + 1) // 2)
        expected += sum((s + i) % states + 1 for i in range(tail))
        answer = engine.repeat(0, length, s)
        assert answer == ((s + length) % states, expected)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
    return scans, joins


def main(path):
    spec = spec_from_file_location("interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, width, states in ((0, 1, 2), (1, 4, 1), (13, 1, 7),
                                 (31, 4, 1), (77, 5, 11), (61, 9, 83)):
            mixed(base, seed, n, width, states)
    large(base, (1, 3, 7, 4, 5, 3, 2, 8, 7, 9, 0))
    large(base, tuple(range(1, 151)) + (0,))
    large(base, tuple(range(1, 151)) + (149,))
    for states, n, starts in ((97, 2**60 - 1, (0,)), (97, 2**60 - 1, range(97)),
                              (193, 112, (0,))):
        old = counts(base, states, n, starts)
        new = counts(lambda *a, **k: make(base, *a, **k), states, n, starts)
        print(states, "states", n, "steps", len(starts), "starts",
              "scans and joins", old, new)
    print("Checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
