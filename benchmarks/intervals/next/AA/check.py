"""Run with a path to the reviewed interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys
from weakref import ref

from candidate import make


class Box:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "data", value)

    def reject(self, *args):
        raise AssertionError("opaque object inspected or changed")

    __bool__ = __eq__ = __ne__ = __iter__ = __setattr__ = __delattr__ = reject


def compose(left, right):
    a, b = left.data
    c, d = right.data
    return Box((c * a % 1009, (c * b + d) % 1009))


def plain(reply):
    assert type(reply) is tuple and len(reply) == 2 and type(reply[0]) is int
    assert type(reply[1]) is Box
    return reply[0], reply[1].data


def differential(base, rng, n, width, states):
    # An affine transformation per item. Order, position and state all matter.
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        a, b = 1, 0
        for i, x in enumerate(piece, offset):
            v = x.data
            p, q = 1 + (v + state) % 7, 5 * i + 13 * v + state
            a, b = (a * p) % 1009, (b * p + q) % 1009
            state = (state * state + v + i) % states
        return state, Box((a, b))

    unit = Box((1, 0))
    records = [Box(rng.randrange(20)) for _ in range(n)]
    args = tuple(records), scan, compose, unit
    candidate = make(base, *args, width=width, states=states)
    original = base(*args, width=width, states=states)
    saved = []

    def check(verb, *params):
        actual = getattr(candidate, verb)(*params)
        correct = getattr(original, verb)(*params)
        if verb in ("replace", "clear"):
            assert actual is correct is None
        else:
            expected = plain(correct)
            assert plain(actual) == expected, (verb, params[:3], n, width, states)
            if verb == "query":
                lo, hi, state = params
                oracle = scan(tuple(records[lo:hi]), lo, state) if lo < hi else (state, unit)
                assert plain(oracle) == expected
            elif params[1] <= 128:
                index, count, state = params
                total = unit
                for _ in range(count):
                    state, step = scan((records[index],), index, state)
                    total = compose(total, step)
                assert plain((state, total)) == expected
            saved.append((actual, expected))

    check("query", 0, n, 0)
    check("replace", ())
    check("query", n, n, states - 1)
    if n:
        for count in (0, 1, 2, 8, 9, 27, 127, 2**63 - 1):
            check("repeat", 0, count, states - 1)
        for edge in (0, n // 2, n - 1):
            for _ in range(4):
                record = Box(rng.randrange(100))
                check("replace", ((edge, record),))
                records[edge] = record
                check("query", 0, n, 0)
                check("query", edge, n, 0)
    for i in range(108):
        op = rng.randrange(12)
        state = rng.randrange(states)
        if op == 0:
            check("clear")
        elif n and op < 3:
            idx = rng.randrange(n)
            edits = [(idx, records[idx]), (idx, Box(rng.randrange(15)))]
            if i % 2:
                edits.extend((rng.randrange(n), Box(rng.randrange(12))) for _ in range(5))
            edits.append((idx, Box(rng.randrange(12))))
            check("replace", tuple(edits))
            for j, item in edits:
                records[j] = item
            check("query", 0, n, state)
            check("repeat", idx, 10**12 + i, state)
        elif n and op < 6:
            check("repeat", rng.randrange(min(n, 3)), rng.randrange(112), state)
        else:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            check("query", lo, hi, state)
    weak = ref(candidate)
    del candidate, original
    assert weak() is None
    assert all(plain(answer) == expected for answer, expected in saved)
    return len(saved)


class Work:
    def __init__(self, states):
        self.items = self.scans = self.joins = 0
        self.states = states

    def scan(self, piece, offset, state):
        self.items += len(piece)
        self.scans += 1
        return (state + len(piece)) % self.states, sum(piece)

    def join(self, a, b):
        self.joins += 1
        return a + b


def examples(base):
    for case, width, states in (("disjoint", 16, 1), ("expand", 32, 1),
                                ("edits", 64, 1), ("local", 64, 1),
                                ("cycle", 32, 113), ("rotate", 64, 3),
                                ("churn", 64, 17)):
        reference = None
        counts = []
        for factory in (base, lambda *args, **kw: make(base, *args, **kw)):
            work = Work(states)
            engine = factory(tuple(range(4099)), work.scan, work.join, 0,
                             width=width, states=states)
            if case == "disjoint":
                results = [engine.query(i, i + 256) for i in range(0, 4096, 256)]
            elif case == "expand":
                results = [engine.query(0, i) for i in range(256, 4097, 16)]
            elif case in ("edits", "local"):
                results = [engine.query(0, 4099)]
                for i in range(24):
                    pos = 1024 + i if case == "local" else i * 131
                    engine.replace(((pos, -1 - i),))
                    results.append(engine.query(0, 4099))
            elif case == "cycle":
                results = [engine.repeat(7, 2**50 + 37)]
            else:
                results = [engine.query(0, 4099 - i, i % states) for i in range(32)]
            if reference is not None:
                assert results == reference
            reference = results
            counts.append((work.items, work.scans, work.joins))
        print(case, "items/scans/joins", *counts)


def shared_cycles(base):
    # Several transient paths enter the same cycle at different positions.
    graph = (1, 2, 3, 1, 5, 3, 2, 5)

    def scan(piece, offset, state):
        value = Box((1, 0))
        for i in range(offset, offset + len(piece)):
            value = compose(value, Box((state + 2, i + state)))
            state = graph[state]
        return state, value

    args = (None,) * 130, scan, compose, Box((1, 0))
    a = make(base, *args, states=8)
    b = base(*args, states=8)
    for state in (4, 7, 0, 6, 5, 2, 3, 1):
        for count in (10**15 + 1, 1, 2, 4, 9, 55, 2**63 - 1):
            assert plain(a.repeat(3, count, state)) == plain(b.repeat(3, count, state))
    for i in range(130):
        assert plain(a.repeat(i, 10)) == plain(b.repeat(i, 10))
    for count in range(180):
        assert plain(a.repeat(3, count)) == plain(b.repeat(3, count))


def main(path):
    spec = spec_from_file_location("interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    total = 0
    for seed in (1, 2):
        rng = Random(seed)
        for length, width in ((0, 1), (1, 4), (27, 1), (54, 5), (147, 13)):
            for states in (1, 2, 7, 31):
                total += differential(base, rng, length, width, states)
    print(total, "saved ordered replies passed")
    # A legal None contribution, and two independent indices on shared input.
    data = (None,) * 96
    scan = lambda p, i, s: ((s + len(p)) % 3, None)
    a, b = (make(base, data, scan, lambda x, y: None, None, width=3, states=3)
            for _ in range(2))
    for i in range(40):
        assert a.query(i, 96, 2) == ((98 - i) % 3, None)
        assert b.repeat(1, i, 0) == (i % 3, None)
        if i % 3 == 0:
            a.clear()
    shared_cycles(base)
    examples(base)


if __name__ == "__main__":
    main(sys.argv[1])
