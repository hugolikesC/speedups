"""Small differential checks. Pass the path of the inspected interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """An immutable payload whose equality, order, hash and truth are off limits."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __lt__ = __bool__ = __setattr__ = forbidden


def engines(base, items, scan, join, identity, width, states):
    a = base(items, scan, join, identity, width=width, states=states)
    b = make(base, items, scan, join, identity, width=width, states=states)
    return a, b


def words(base, n, width, states, rng):
    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        result = []
        for i, item in enumerate(piece, offset):
            result.append((i, q, item.value))
            q = (3 * q + item.value + i) % states
        return q, Box(tuple(result))

    def join(left, right):
        return Box(left.value + right.value)

    source = tuple(Box(i % 9) for i in range(n))
    raw = list(source)
    unit = Box(())
    pair = engines(base, source, scan, join, unit, width, states)
    saved = []

    def verify(indices, start, method, *args):
        q = start
        expected = []
        for i in indices:
            x = raw[i].value
            expected.append((i, q, x))
            q = (q * 3 + x + i) % states
        for engine in pair:
            reply = getattr(engine, method)(*args, start)
            assert type(reply) is tuple and len(reply) == 2
            assert type(reply[0]) is int and type(reply[1]) is Box
            assert reply[0] == q and reply[1].value == tuple(expected)
            if not expected:
                assert reply[1] is unit
        if len(saved) < 20:
            saved.append((reply, q, tuple(expected)))

    def replace(changes):
        for i, x in changes:
            raw[i] = x
        for engine in pair:
            assert engine.replace(changes) is None

    verify(range(n), 0, "query", 0, n)
    replace(())
    if n:
        # Repeated positions, neighboring writes, separated edits and a new site.
        for t in range(16):
            site = n // 3 if t < 10 else (2 * n) // 3
            replace(((site, Box(3)), (site, Box(t))))
            if t % 5 != 4:
                replace(((min(n - 1, site + 1), Box(-t)), (n - 1, Box(t + 1))))
            verify(range(n), t % states, "query", 0, n)
            verify(range(n), t % states, "query", 0, n)
            verify(range(n // 2, n), 0, "query", n // 2, n)

    def pick(count):
        return int(rng.random() * count)

    for t in range(120):
        q = pick(states)
        action = pick(12)
        if action == 0:
            for engine in pair:
                assert engine.clear() is None
        elif n and action <= 3:
            replace(tuple((pick(n), Box(pick(17))) for _ in range(pick(9))))
        elif n and action <= 6:
            i, count = pick(n), pick(30)
            verify([i] * count, q, "repeat", i, count)
        else:
            lo, hi = sorted((pick(n + 1), pick(n + 1))) if t % 3 else (0, n)
            verify(range(lo, hi), q, "query", lo, hi)
    for engine in pair:
        assert engine.clear() is None
    del engine, pair
    assert all(reply[0] == q and reply[1].value == value for reply, q, value in saved)


def powers(base):
    # Noncommuting first/last observations with a compact sum over a 7-cycle.
    def join(a, b):
        if a is None:
            return b
        if b is None:
            return a
        return a[0], b[1], a[2] + b[2]

    def scan(piece, offset, q):
        start = q
        total = 0
        for i, x in enumerate(piece, offset):
            total += x - i + q
            q = (q + 1) % 7
        return q, (start, q, total)

    raw = tuple(range(39))
    pair = engines(base, raw, scan, join, None, 8, 7)
    for engine in pair:
        for i in range(len(raw)):
            assert engine.repeat(i, 2, 6) == (1, (6, 1, 6))
        for x in (3, -9, 101):
            assert engine.replace(((3, -5), (3, x))) is None
            for q in (0, 3, 6):
                for count in (0, 1, 2, 9, 1 << 40, (1 << 63) - 1):
                    end = (q + count) % 7
                    cycles, tail = divmod(count, 7)
                    total = count * (x - 3) + cycles * 21
                    total += sum((q + i) % 7 for i in range(tail))
                    expected = (q, end, total) if count else None
                    reply = engine.repeat(3, count, q)
                    assert type(reply) is tuple and reply == (end, expected)
                    assert type(reply[0]) is int
                    if count:
                        assert type(reply[1]) is tuple and all(type(v) is int for v in reply[1])


def first_present(base):
    # The first present object wins. A change on the right can preserve
    # the left sibling by identity. Include an incomplete final block.
    def scan(piece, offset, state):
        return state, next((x for x in piece if x is not None), None)

    def join(a, b):
        return a if a is not None else b

    items = tuple(Box(i) for i in range(35))
    for engine in engines(base, items, scan, join, None, 4, 1):
        assert engine.query(0, 35)[1] is items[0]
        for i in (4, 12, 20, 28, 34, 0, 1, 2, 3):
            engine.replace(((i, None),))
            want = 0 if i >= 4 else i+1 if i < 3 else 5
            assert engine.query(0, 35)[1] is items[want]
        assert engine.query(0, 5) == (0, None)


def counts(factory, states, rounds):
    # Distinct inputs to the unchanged suffix must not share an answer.
    visits = joins = 0

    def scan(piece, offset, q):
        nonlocal visits
        visits += len(piece)
        total = 0
        for x in piece:
            total += x + q
            q = (q + x) % states
        return q, total

    def join(x, y):
        nonlocal joins
        joins += 1
        return x + y

    n, at = 4096, 211
    args = ((0,) * n, scan, join, 0)
    engine = factory(*args, width=64, states=states)
    assert engine.query(0, n) == (0, 0)
    for x in range(1, rounds + 1):
        assert engine.replace(((at, x),)) is None
        assert engine.query(0, n) == (x % states, x + (n - at - 1) * (x % states))
    return visits, joins


def main(path):
    spec = spec_from_file_location("checked_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 1), (1, 9), (13, 1), (27, 5), (58, 8), (67, 128), (131, 7)):
            for states in (1, 5):
                words(base, n, width, states, rng)
    powers(base)
    first_present(base)
    for states, rounds in ((1, 80), (5, 80), (1, 0), (81, 80)):
        original = counts(base, states, rounds)
        candidate = counts(lambda *a, **kw: make(base, *a, **kw), states, rounds)
        print(states, "states,", rounds, "edits, (scanned items, joins),",
              "original", original, "candidate", candidate)
    print("Differential and repetition checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
