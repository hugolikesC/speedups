"""Differential checks for editable label sheets and repeated print runs."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque data compared, converted or mutated")

    __setattr__ = __delattr__ = __repr__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


WIDTH = 23
EMPTY = Opaque((0, 0, 0, 0, 0, None, None))
BLANK = Opaque(())


def pack(piece, offset, used):
    """Count labels, advances, waste, row and column sums and wrap offsets."""
    advances = waste = rows = cols = 0
    first = last = None
    for i, item in enumerate(piece, offset):
        if used + item.value > WIDTH:
            advances += 1
            waste += WIDTH - used
            used = 0
            if first is None:
                first = i
            last = i
        rows += advances
        cols += used
        used += item.value
    return used, Opaque((len(piece), advances, waste, rows, cols, first, last))


def combine(a, b):
    n, p, waste, rows, cols, first, last = a.value
    m, q, loss, r, c, left, right = b.value
    return Opaque((n + m, p + q, waste + loss, rows + r + p * m, cols + c,
                   first if first is not None else left,
                   right if right is not None else last))


def layout(data, start, stop, used):
    """Place each label on a sheet and read back its coordinates."""
    ends = [used]
    positions, breaks = [], []
    for i in range(start, stop):
        size = data[i]
        if size > WIDTH - ends[-1]:
            ends.append(0)
            breaks.append(i)
        positions.append((len(ends) - 1, ends[-1]))
        ends[-1] += size
    return ends[-1], (len(positions), len(breaks), sum(WIDTH - x for x in ends[:-1]),
                      sum(y for y, x in positions), sum(x for y, x in positions),
                      breaks[0] if breaks else None, breaks[-1] if breaks else None)


def uniform(data, index, n, used):
    """Closed form for any count, including the maximum legal print run."""
    size = data[index]
    first = min(n, (WIDTH - used) // size)
    cols = used * first + size * first * (first - 1) // 2
    used += size * first
    if first == n:
        return used, (n, 0, 0, 0, cols, None, None)
    per_row = WIDTH // size
    whole, tail = divmod(n - first, per_row)
    advances = whole + int(tail > 0)
    waste = WIDTH - used + (advances - 1) * (WIDTH % size)
    rows = per_row * whole * (whole + 1) // 2 + tail * (whole + 1)
    cols += size * (whole * per_row * (per_row - 1) + tail * (tail - 1)) // 2
    return size * (tail or per_row), (n, advances, waste, rows, cols, index, index)


def visible(piece, offset, state):
    labels = tuple((i, item.value) for i, item in enumerate(piece, offset) if item.value)
    return 0, Opaque(labels) if labels else BLANK


def concatenate(a, b):
    if not a.value:
        return b
    if not b.value:
        return a
    return Opaque(a.value + b.value)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(pair, want, context):
    if type(pair) is not tuple or len(pair) != 2 or type(pair[1]) is not Opaque:
        raise AssertionError((context, "invalid reply structure"))
    actual = (pair[0], pair[1].value)
    if not exact(actual, want):
        raise AssertionError((context, "expected", want, "received", actual))


def exercise(base, make, name, raw, actions, listing=False):
    items = tuple(map(Opaque, raw))
    data = list(raw)
    scan, join, unit, states = ((visible, concatenate, BLANK, 1) if listing
                                else (pack, combine, EMPTY, WIDTH + 1))
    ref = base(items, scan, join, unit, width=3, states=states)
    test = make(base, items, scan, join, unit, width=3, states=states)
    saved, counts = [], Counter()
    for step, (op, args) in enumerate(actions, 1):
        counts[op] += 1
        params = args
        if op == "replace":
            params = (tuple((i, Opaque(v)) for i, v in args),)
            for i, v in args:
                data[i] = v
        elif op in ("query", "repeat"):
            i, k, state = args
            if listing:
                ids = range(i, k) if op == "query" else (i,) * k
                want = 0, tuple((j, data[j]) for j in ids if data[j])
            else:
                want = (layout if op == "query" else uniform)(data, i, k, state)
        for kind, engine in (("original", ref), ("candidate", test)):
            context = name, step, kind, op, args
            answer = getattr(engine, op)(*params)
            if op in ("replace", "clear"):
                if answer is not None:
                    raise AssertionError((context, "mutator must return None"))
            else:
                verify(answer, want, context)
                saved.append((answer, want, context))
    del ref, test, engine
    for answer, want, context in saved:
        verify(answer, want, context)
    if not exact(tuple(x.value for x in items), raw):
        raise AssertionError((name, "initial input mutated"))
    print(name, dict(counts), len(saved), "retained replies checked")


def ordinary():
    rng = Random(1)
    for turn in range(24):
        lo = rng.randrange(14)
        hi = rng.randrange(20, 39)
        yield "query", (lo, hi, rng.randrange(24))
        pos = rng.randrange(lo, hi)
        yield "repeat", (pos, rng.randrange(35), rng.randrange(24))
        edits = tuple((rng.randrange(38), rng.randrange(1, 24)) for _ in range(turn % 5))
        yield "replace", edits
        yield "query", (0, 38, 0)
        if turn % 7 == 5:
            yield "clear", ()
    yield "query", (38, 38, 23)


def rotations():
    # Width three on a 23-column sheet has a seven-state cycle. Starting
    # at column one enters that cycle before reaching its stored origin.
    for n, q in ((1, 12), (3, 12), (7, 12), (8, 1), (5, 1), (11, 1)):
        yield "repeat", (5, n, q)
    for q in range(24):
        for n in (0, 1, 6, 7, 8, 10, 11, 12, 7 * 255, 7 * 256, 7 * 257, 2**63 - 1):
            yield "repeat", (5, n, q)
    # Cross both the product cache limit and the recent reply limit.
    for j in range(513):
        yield "repeat", (5, 7 * (256 * (j + 1) + 1 + j % 254) + j % 7, 12)
    for width in (23, 1, 8, 3):
        yield "query", (0, 14, 5)
        yield "replace", ((5, 2), (8, width), (5, width))
        yield "repeat", (5, 2**63 - 1, 1)
        yield "repeat", (8, 2**63 - 1, 1)
        yield "query", (0, 14, 5)
        yield "clear", ()
        yield "repeat", (5, 7 * 257, 12)


def cuts():
    for edits in ((), ((23, 0),), ((24, 18), (24, 0)), ((37, 9), (0, 0)),
                  ((6, 0), (17, 13), (32, 6)), tuple((i, 0) for i in range(0, 38, 3)),
                  ((22, 8), (11, 9), (11, 0)), ((23, 1), (24, 2))):
        yield "replace", edits
        for a, b in ((1, 38), (3, 36), (18, 28), (7, 34), (21, 27),
                     (0, 38), (5, 23), (23, 37), (21, 28), (0, 38), (0, 0)):
            yield "query", (a, b, 0)
        yield "repeat", (23, 4, 0)
    yield "clear", ()
    yield "query", (0, 38, 0)


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("original", original).Interval
    make = load("candidate", candidate).make
    rng = Random(2)
    exercise(base, make, "sheet", tuple(rng.randrange(1, 24) for _ in range(38)), ordinary())
    exercise(base, make, "rotations", (3,) * 14, rotations())
    exercise(base, make, "cuts", tuple(i % 8 for i in range(38)), cuts(), True)
    print("checks passed")


if __name__ == "__main__":
    main(argv[1], argv[2])
