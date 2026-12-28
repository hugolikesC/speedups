"""Differential tests and repeat work counts. Argument is the trusted interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object accessed outside callback")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __bool__ = forbidden
    __repr__ = __str__ = __lt__ = __gt__ = __reduce__ = forbidden


def verify_pair(pair, state, events):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and pair[0] == state
    assert type(pair[1]) is Box and pair[1].value == events


def mixed(base, seed, states, width):
    rand = Random(seed)
    n = 43
    data = [Box(rand.randrange(7)) for _ in range(n)]

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, item in enumerate(piece, offset):
            trace.append((i, item.value, state))
            state = (state * (1 + item.value % 3) + i + item.value) % states
        return state, Box(tuple(trace))

    def concat(a, b):
        return Box(a.value + b.value)

    args = tuple(data), scan, concat, Box(())
    ref = base(*args, width=width, states=states)
    test = make(base, *args, width=width, states=states)
    saved = []

    def compare(repeating, x, y, state):
        places = [x] * y if repeating else range(x, y)
        q, records = state, []
        for i in places:
            number = data[i].value
            records.append((i, number, q))
            q = (q + (number % 3) * q + number + i) % states
        expected = tuple(records)
        for engine in (test, ref):
            call = engine.repeat if repeating else engine.query
            answer = call(x, y, state)
            verify_pair(answer, q, expected)
            if engine is test:
                saved.append((answer, q, expected))

    compare(False, 0, n, 0)
    compare(False, 4, 4, states - 1)
    compare(True, 0, 0, states - 1)
    compare(True, 3, 151, 0)
    for i in range(190):
        s = rand.randrange(states)
        if i % 43 == 42:
            assert ref.clear() is None and test.clear() is None
        elif i % 7 == 0:
            updates = [(rand.randrange(n), Box(rand.randrange(7))) for _ in range(i % 11)]
            if i % 3 == 0:
                updates.extend(((3, Box(5)), (3, data[3]), (3, Box(2))))
            edits = tuple(updates)
            assert ref.replace(edits) is None and test.replace(edits) is None
            for j, item in edits:
                data[j] = item
            compare(False, 0, n, s)
            compare(True, 3, 48, s)
        elif i % 2:
            x = rand.randrange(n + 1)
            compare(False, x, rand.randrange(x, n + 1), s)
        else:
            compare(True, rand.randrange(5), rand.randrange(160), s)
    return saved


def directed(base):
    # A transient leads to a 3-cycle, with a second path entering mid-cycle.
    succ = (1, 2, 3, 4, 2, 6, 3, 7)

    def scan(piece, offset, state):
        trace = ()
        for i, item in enumerate(piece, offset):
            trace += ((i, state, item.value),)
            state = succ[state]
        return state, Box(trace)

    def concat(left, right):
        return Box(left.value + right.value)

    args = (Box(6), Box(6)), scan, concat, Box(())
    a = make(base, *args, states=len(succ), width=1)
    b = make(base, *args, states=len(succ), width=1)
    first = a.repeat(1, 137, 0)
    for source in (5, 4, 2, 6, 0, 1, 3, 7):
        for n in range(31):
            q, expected = source, []
            for _ in range(n):
                expected.append((1, q, 6))
                q = succ[q]
            verify_pair(a.repeat(1, n, source), q, tuple(expected))
    assert a.replace(((1, Box(-2)), (1, Box(8)))) is None
    assert a.repeat(1, 137)[1].value[0] == (1, 0, 8)
    assert a.clear() is None
    verify_pair(b.repeat(1, 137), first[0], first[1].value)
    assert first[1].value[0] == (1, 0, 6)
    assert a.query(1, 2)[1].value[0] == (1, 0, 8)

    def none_scan(piece, offset, state):
        return state, None

    e = make(base, (None,), none_scan, lambda a, b: None, None, states=10**12)
    assert e.repeat(0, 2**63 - 1, 123) == (123, None)
    empty = make(base, (), none_scan, lambda a, b: None, None)
    assert empty.query(0, 0) == (0, None)


def long_order(base):
    # A contribution maps each of four incoming modes to a final mode.
    # These functions need not commute or have inverses.
    maps = ((1, 0, 3, 2), (2, 1, 0, 3), (0, 3, 2, 1), (0, 0, 1, 2))
    unit = Box(tuple(range(4)))

    def join(left, right):
        return Box(tuple(right.value[i] for i in left.value))

    def scan(piece, offset, state):
        value = unit
        for i, item in enumerate(piece, offset):
            value = join(value, Box(maps[(state + i) % 4]))
            state = item.value[state]
        return state, value

    items = (Box((1, 2, 0, 0, 3)), Box((0, 3, 4, 2, 1)))
    ref = base(items, scan, join, unit, states=5)
    engine = make(base, items, scan, join, unit, states=5)
    for j in range(2):
        for s in range(5):
            for count in (2**63 - 1, 2**58, 10**14 + s, 65537, 11, 2, 0):
                q, expected = ref.repeat(j, count, s)
                verify_pair(engine.repeat(j, count, s), q, expected.value)


def counts(base, candidate, states, requests):
    # Only these diagnostic wrappers count calls. Values are independent
    # of the counters. Every item advances the state by one.
    visits = joins = 0

    def scan(piece, offset, state):
        nonlocal visits
        visits += 1
        assert len(piece) == 1
        return (state + 1) % states, state + offset

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    args = (None,) * 300, scan, join, 0
    engine = make(base, *args, states=states) if candidate else base(*args, states=states)
    for i, n, s in requests:
        turns, rem = divmod(n, states)
        score = i * n + turns * (states * (states - 1) // 2)
        score += sum((s + k) % states for k in range(rem))
        result = engine.repeat(i, n, s)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == ((s + n) % states, score)
    return visits, joins


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    directed(base)
    long_order(base)
    for seed in (1, 2):
        for states, width in ((1, 1), (3, 6), (19, 3), (257, 8), (7, 100)):
            for answer, end, expected in mixed(base, seed, states, width):
                verify_pair(answer, end, expected)

    huge = 2**63 - 1
    runs = [(2, huge - 17 * s, s) for s in range(37)]
    churn = [(i, 1, 0) for i in range(300)] * 2
    for name, states, tasks in (("one long run", 37, runs[:1]),
                                ("rotations", 37, runs), ("churn", 1, churn)):
        print(name, len(tasks), "baseline and candidate (scans, joins)",
              counts(base, False, states, tasks), counts(base, True, states, tasks))
    print("Differential checks passed.")


if __name__ == "__main__":
    main(argv[1])
