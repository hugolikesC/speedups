"""Differential checks and transparent callback counts. Supply a trusted interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make = load("candidate", Path(__file__).with_name("candidate.py")).make


class Box:
    __slots__ = ("raw",)
    __hash__ = None

    def __init__(self, raw):
        object.__setattr__(self, "raw", raw)

    def forbidden(*args):
        raise AssertionError("opaque object used outside the callback contract")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def affine(states):
    # Contributions are ordered affine maps modulo a prime.
    def compose(a, b):
        return (a[0] * b[0]) % 1009, (a[1] * b[0] + b[1]) % 1009

    def scan(items, offset, state):
        v = (1, 0)
        for i, item in enumerate(items, offset):
            raw = item.raw if type(item) is Box else int(item) + 19 * (type(item) is bool)
            x = raw[state] if type(raw) is tuple else raw
            v = compose(v, (state + 2 * x + 3, i + x + 5 * state))
            state = x if type(raw) is tuple else ((x + 1) * state + i + x + 1) % states
        return state, Box(v)

    return scan, lambda a, b: Box(compose(a.raw, b.raw)), Box((1, 0))


def first(states):
    def scan(items, offset, state):
        return state, next((x for x in items if x.raw), None)

    return scan, lambda a, b: b if a is None else a, None


def four(states):
    # False and 0 must stay distinct. None is also a nonempty product.
    symbols = (False, 0, True, None)

    def rank(x):
        return next(i for i, v in enumerate(symbols) if x is v)

    def scan(items, offset, state):
        return state, symbols[sum(x.raw for x in items) % 4]

    return scan, lambda a, b: symbols[(rank(a) + rank(b)) % 4], False


def counted(scan, join):
    calls = [0, 0, 0]

    def read(piece, offset, state):
        assert type(piece) is tuple and piece
        calls[0] += 1
        calls[1] += len(piece)
        return scan(piece, offset, state)

    def combine(a, b):
        calls[2] += 1
        return join(a, b)

    return read, combine, calls


def snapshot(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    v = pair[1]
    return pair[0], type(v), v.raw if type(v) is Box else v


def replay(base, items, width, states, events, law=affine, name=None):
    scan, join, zero = law(states)
    read, combine, before = counted(scan, join)
    old = base(items, read, combine, zero, width=width, states=states)
    read, combine, after = counted(scan, join)
    new = make(base, items, read, combine, zero, width=width, states=states)
    data, saved = list(items), []
    for step, (op, *args) in enumerate(events):
        actual = getattr(new, op)(*args)
        expected = getattr(old, op)(*args)
        if op in ("replace", "clear"):
            assert actual is expected is None
            if op == "replace":
                for i, v in args[0]:
                    data[i] = v
            continue
        target = snapshot(expected)
        assert snapshot(actual) == target, (step, op, args)
        saved.append((actual, target))
        i, size, *start = args
        q = start[0] if start else 0
        if op == "query":
            direct = scan(tuple(data[i:size]), i, q) if size > i else (q, zero)
        elif size <= 64:
            total = zero
            for _ in range(size):
                q, v = scan((data[i],), i, q)
                total = join(total, v)
            direct = q, total
        else:
            continue
        assert snapshot(direct) == target
        if size == (i if op == "query" else 0):
            assert actual[1] is zero
    for reply, target in saved:
        assert snapshot(reply) == target
    if name:
        print(name, len(events), tuple(before), tuple(after))
    return len(events)


def mixed(rng, items, states):
    n = len(items)
    events = [("query", lo, hi, lo % states)
              for lo in range(n + 1) for hi in range(lo, n + 1)]
    for _ in range(120):
        q, pos = rng.randrange(states), rng.randrange(n)
        kind = rng.randrange(9)
        if kind <= 2:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            events.append(("query", lo, hi, q))
        elif kind <= 5:
            count = rng.choice([0, 1, 2, states, states + 1, rng.getrandbits(61), 2**63 - 1])
            events.append(("repeat", pos, count, q))
        elif kind == 6:
            events.append(("clear",))
        else:
            edits = ((pos, Box(3)), (rng.randrange(n), Box(2)), (pos, Box(5)))
            events.append(("replace", edits))
    return events


def main(base):
    rng = Random(1)
    total = replay(base, (), 7, 2, [("query", 0, 0, 1), ("replace", ()), ("clear",)])
    for states, law in [(1, affine), (9, affine), (12, affine), (1, first), (1, four)]:
        for w in (1, 6, 29):
            items = tuple(Box(i % 6) for i in range(19))
            events = mixed(rng, items, states)
            total += replay(base, items, w, states, events, law)

    items = tuple(Box(i % 7) for i in range(77))
    edits = [("query", 0, 77)]
    for pos in (0, 0, 1, 2, 15, 25, 25, 25, 76, 76, 75, 75, 24, 24, 72, 72, 0):
        edits.extend([("replace", ((pos, Box(0)), (pos, Box(rng.randrange(7))))),
                      ("query", 0, 77), ("query", 2, 76), ("repeat", pos, 63)])
    edits.extend([("replace", tuple(enumerate(reversed(items)))), ("query", 0, 77),
                  ("clear",), ("query", 1, 74), ("query", 3, 76), ("query", 0, 77)])
    for law in (first, four, affine):
        for w in (1, 8, 100):
            total += replay(base, items, w, 1, edits, law)
    typed = [("repeat", 0, 20), ("query", 0, 2), ("replace", ((0, 1), (1, True))),
             ("query", 0, 2), ("repeat", 0, 20), ("replace", ((0, True), (1, 1))),
             ("repeat", 1, 2**63 - 1), ("query", 0, 2)]
    total += replay(base, (True, 1), 1, 3, typed)
    total += replay(base, (True, 1), 1, 1, typed)
    # All three-state maps, including tails joining cycles discovered from another start.
    steps = [("repeat", 1, length, state) for state in range(3)
             for length in (2**63 - 1, 1, 2, 3, 4, 7, 2**60 - 37)]
    for edges in product(range(3), repeat=3):
        total += replay(base, (Box(0), Box(edges)), 1, 3, steps)
    spans = [("query", a, b) for b in range(78) for a in range(b + 1)]
    total += replay(base, items, 11, 1, spans + spans[:10], four)

    print("stream operations (reference scans, items, joins) (candidate scans, items, joins)")
    n = 1024
    items = tuple(Box(i % 17) for i in range(n))
    full = [("query", 0, n)]
    total += replay(base, items, 16, 1, full, name="cold")
    hot = full + [op for i in range(32)
                  for op in (("replace", ((347, Box(i)),)), ("query", 0, n))]
    total += replay(base, items, 16, 1, hot, name="hot")
    seam = full + [op for i in range(32) for op in (
        ("replace", ((319, Box(i + 1)), (320, Box(i)))), ("query", 0, n))]
    seam.extend([("replace", ((4, Box(5)),)), ("query", 0, n)])
    total += replay(base, items, 16, 1, seam, name="seam")
    total += replay(base, items, 16, 1, seam, first, "unchanged")
    windows = [("query", 19 + 5 * i, n - 9 - 7 * j) for i in range(12) for j in range(12)]
    total += replay(base, items, 64, 1, windows, name="crossing")
    total += replay(base, items, 64, 1, windows, first, "alias")
    runs = [("repeat", 3, 2**50 + 31 * (i % 7) + i % 9, i % 31) for i in range(62)]
    total += replay(base, (Box(0),) * 4, 16, 31, runs, name="cycle")
    total += replay(base, items, 16, 1,
                    [("repeat", 23, 2**k - 1) for k in range(1, 64)], first, "fixed")
    rng = Random(2)
    data = items + items
    ranges = [("query", *sorted((rng.randrange(2049), rng.randrange(2049))))
              for _ in range(180)]
    total += replay(base, data, 64, 1, ranges, name="scattered")
    edits = [("query", 0, len(data))]
    for _ in range(60):
        changes = tuple((rng.randrange(len(data)), Box(rng.randrange(30)))
                        for _ in range(rng.choice((1, 2, 3, 8))))
        edits.extend([("replace", changes), ("query", 0, len(data))])
    total += replay(base, data, 64, 1, edits, name="churn")
    total += replay(base, data, 64, 1, edits, first, "churn-first")
    runs = [("repeat", rng.randrange(6), rng.getrandbits(62), rng.randrange(19))
            for _ in range(130)]
    total += replay(base, data[:6], 64, 19, runs, name="varied")
    print("passed", total, "operations with retained replies")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply the path to a trusted interval.py")
    main(load("reference_interval", sys.argv[1]).Interval)
