"""Untimed audit. Arguments are interval.py followed by candidate.py."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, key, value):
        raise AssertionError("immutable value")

    def __eq__(self, other):
        raise AssertionError("opaque comparison")

    def __bool__(self):
        raise AssertionError("opaque truth test")


def matches(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is Box:
        return matches(actual.value, expected.value)
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            matches(x, y) for x, y in zip(actual, expected))
    return actual == expected


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pack(piece, offset, fill):
    # Cartons take eight units. A zero line seals a partial carton.
    assert type(piece) is tuple and piece
    units = closed = 0
    log = []
    for i, row in enumerate(piece, offset):
        q = row.value
        log.append((i, q, fill, q == 0))
        units += q
        if q == 0:
            closed += int(fill != 0)
            fill = 0
        else:
            full, fill = divmod(fill + q, 8)
            closed += full
    return fill, Box((units, closed, tuple(log[:3]), tuple(log[-3:])))


def combine(left, right):
    a, b, head, tail = left.value
    x, y, front, back = right.value
    return Box((a + x, b + y, (head + front)[:3], (tail + back)[-3:]))


def carton_oracle(rows, kind, lo, hi, fill):
    if kind == "repeat":
        q = rows[lo]
        # Read the boundaries arithmetically even for huge counts.
        def sample(t):
            before = (fill + t * q) % 8 if q or t == 0 else 0
            return lo, q, before, not q
        head = tuple(sample(i) for i in range(min(3, hi)))
        tail = tuple(sample(i) for i in range(max(0, hi - 3), hi))
        closed = (fill + q * hi) // 8 if q else int(hi > 0 and fill > 0)
        return sample(hi)[2], Box((q * hi, closed, head, tail))

    log = []
    closed = units = 0
    for i in range(lo, hi):
        q = rows[i]
        log.append((i, q, fill, not q))
        if not q and fill:
            closed += 1
            fill = 0
        for _ in range(q):
            fill += 1
            units += 1
            if fill == 8:
                closed += 1
                fill = 0
    return fill, Box((units, closed, tuple(log[:3]), tuple(log[-3:])))


def first_rule(piece, offset, state):
    # Return the actual winning object so unchanged winners can stop repairs.
    for row in piece:
        if row.value is not None:
            return 0, row
    return 0, BLANK


BLANK = Box(None)


def prefer(left, right):
    return right if left.value is None else left


def rule_oracle(rows, kind, lo, hi, state):
    if kind == "repeat":
        return 0, Box(rows[lo] if hi else None)
    return 0, Box(next((v for v in rows[lo:hi] if v is not None), None))


def run(base, make, name, rows, callbacks, oracle, operations):
    values = list(rows)
    items = tuple(map(Box, rows))
    scan, join, neutral, states = callbacks
    engines = (base(items, scan, join, neutral, width=4, states=states),
               make(base, items, scan, join, neutral, width=4, states=states))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    writes = 0
    for number, operation in enumerate(operations, 1):
        kind, *args = operation
        counts[kind] += 1
        if kind == "replace":
            edits, = args
            writes += len(edits)
            args = (tuple((i, Box(v)) for i, v in edits),)
            for i, value in edits:
                values[i] = value
            expected = None
        elif kind == "clear":
            expected = None
        else:
            expected = oracle(values, kind, *args)

        for source, engine in zip(("base", "candidate"), engines):
            context = name, number, source, operation
            try:
                result = getattr(engine, kind)(*args)
            except Exception as exc:
                raise AssertionError(("exception", context)) from exc
            if not matches(result, expected):
                raise AssertionError(("immediate mismatch", context))
            if expected is not None:
                saved.append((context, result, expected))

    del engines, engine
    for context, result, expected in saved:
        if not matches(result, expected):
            raise AssertionError(("retained mismatch", context))
    print(name, "calls per engine", sum(counts.values()), counts,
          "writes", writes, "saved replies across engines", len(saved))


def orders(n):
    yield "query", 2, n - 1, 3
    yield "query", 0, n, 3
    yield "query", n, n, 7
    yield "replace", ()
    for turn in range(24):
        i = (turn * 13 + 3) % n
        start = turn % 8
        size = (0, 1, 15, 65, 1023, 2**63 - 1)[turn % 6]
        yield "repeat", i, size, start
        yield "query", 1, n - 3, start
        yield "replace", ((i, 12), ((i + 4) % n, 0), (i, turn % 11))
        yield "query", i, min(n, i + 2), start
        yield "repeat", i, size, start
        yield "query", 1, n - 3, start
        yield "query", 0, n, (start + 2) % 8
        if turn in (8, 17):
            yield "clear",
    # Fill a position's reply cache, then touch more than 64 positions.
    yield "replace", ((5, 3),)
    for i in range(70):
        yield "repeat", 5, 2**62 + i, i % 8
    for i in range(n):
        yield "repeat", i, 33, i % 8
    yield "repeat", 5, 2**62, 0
    yield "replace", ((5, 0),)
    yield "repeat", 5, 2**62, 5


def rules(n):
    # Seventeen blocks, with just three rows in the rightmost one.
    yield "query", 1, n, 0
    yield "query", 0, n, 0
    yield "query", 4, 16, 0
    yield "query", 8, 16, 0
    yield "repeat", 4, 91, 0
    # These edits stay hidden behind the same winner. A short cache hit
    # and a repeat intervene before a full query triggers batched repair.
    yield "replace", ((1, 0), (4, 41), (4, 42))
    yield "replace", ((66, 66),)
    yield "query", 8, 16, 0
    yield "repeat", 4, 91, 0
    yield "query", 0, n, 0
    yield "query", 4, 16, 0
    # Remove winners successively, revealing changes from earlier repairs.
    for i in (0, 1, 4, 9, 33):
        yield "replace", ((i, None),)
        yield "query", 0, n, 0
    yield "query", 0, n - 1, 0
    yield "query", n - 1, n, 0
    yield "replace", ((66, 7), (4, 1))
    yield "query", 3, n - 2, 0
    yield "query", 0, n, 0
    # Defeat exact reply retention and cross the large-batch cutoff.
    for lo in range(65):
        yield "query", lo, lo + 2, 0
    yield "replace", tuple((4, i) for i in range(129))
    yield "query", 4, 6, 0
    yield "query", 0, n, 0
    yield "replace", tuple((i, i) for i in range(0, n, 4))
    yield "query", 1, n - 1, 0
    yield "query", 0, n, 0
    yield "clear",
    yield "query", 0, n, 0
    yield "query", 4, 4, 0
    yield "repeat", 4, 0, 0


def main(reference_path, candidate_path):
    base = load("reference_interval", reference_path).Interval
    make = load("tested_candidate", candidate_path).make
    order = tuple((i * 7 + 3) % 11 for i in range(73))
    run(base, make, "cartons", order, (pack, combine, Box((0, 0, (), ())), 8),
        carton_oracle, orders(len(order)))
    overrides = tuple(i + 1 if i in (0, 4, 9, 33) else None for i in range(67))
    run(base, make, "overrides", overrides, (first_rule, prefer, BLANK, 1),
        rule_oracle, rules(len(overrides)))


if __name__ == "__main__":
    main(*argv[1:])
