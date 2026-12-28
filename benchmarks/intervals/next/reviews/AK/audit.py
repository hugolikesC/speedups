"""Replay tab-aware layout against an independent cursor calculation."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class Opaque:
    """Immutable and unhashable. Only the callbacks and oracle read value."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside the contract")

    __setattr__ = __delattr__ = __eq__ = __lt__ = __bool__ = forbidden


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("expected a nonempty tuple")
    cells = edges = sources = 0
    for i, glyph in enumerate(piece, offset):
        width = glyph.value or (8 - state)
        cells += width
        edges += cells
        sources += width * i
        state = (state + width) % 8
    return state, Opaque((len(piece), cells, edges, sources))


def join(left, right):
    n, x, a, s = left.value
    m, y, b, t = right.value
    return Opaque((n + m, x + y, a + b + m * x, s + t))


def measure(data, lo, hi, column):
    # Use an unbounded absolute cursor, with no fragment summaries.
    cursor = column
    edges = sources = 0
    for index in range(lo, hi):
        before = cursor
        if data[index] == 0:
            cursor = (cursor // 8 + 1) * 8
        else:
            cursor += data[index]
        edges += cursor - column
        sources += index * (cursor - before)
    return cursor % 8, (hi - lo, cursor - column, edges, sources)


def copies(data, index, count, column):
    # After its first occurrence a repeated tab always advances eight cells.
    glyph = data[index]
    first = glyph if glyph else 8 - column
    rest = glyph if glyph else 8
    cells = first + rest * (count - 1) if count else 0
    edges = first * count + rest * count * (count - 1) // 2
    return (column + cells) % 8, (count, cells, edges, index * cells)


def ordinary():
    for j in range(10):
        lo = 5 * j
        yield "query", (lo, lo + 48, j % 8)
        yield "query", (lo, lo + 48, j % 8)
        yield "repeat", (lo + 12, j * 3, (j + 2) % 8)
        yield "replace", ((lo + 12, j % 3),)
        yield "repeat", (lo + 12, j * 3, (j + 2) % 8)
        yield "query", (lo, lo + 48, j % 8)
        if j == 4:
            yield "clear", ()
    yield "replace", ()
    yield "query", (0, 97, 0)
    yield "query", (97, 97, 7)


def adverse():
    # Disjoint fragments, then related requests on both sides of the
    # admission boundary. The rounded interior starts at 17 and ends at 102.
    for i in range(16):
        yield "query", (16*i, 16*i + 16, i % 8)
    for lo in range(1, 13):
        for hi in range(102, 110):
            yield "query", (lo, hi, (lo + hi) % 8)
    for length in (7, 8, 9, 33, 34, 35, 67, 68, 69):
        yield "query", (13, 13 + length, 6)
    yield "clear", ()

    # Nine leaves at width 17. The last contains a single tab. An edit
    # at the front changes the state entering every unchanged suffix.
    long = (1 << 63) - 1
    yield "query", (5, 142, 0)
    yield "repeat", (141, long, 5)
    yield "replace", ((5, 0), (5, 2))
    for state in (0, 7, 0, 3, 7):
        yield "query", (5, 142, state)
    for pos in (5, 21, 22, 38, 39, 140, 141, 142, 4):
        yield "repeat", (pos, 65, 3)
        replacement = 1 if pos in (5, 142) else 2
        yield "replace", ((pos, 1), (pos, 0), (pos, replacement))
        yield "repeat", (pos, 65, 3)
        yield "query", (5, 142, 7)
        yield "query", (5, 142, 0)
        yield "query", (5, 142, 7)
    yield "repeat", (141, long, 5)

    # Change which long interval was seen most recently. Invalidate
    # the earlier tree first outside the new interval, then inside both.
    yield "query", (21, 170, 2)
    yield "replace", ((9, 0),)
    yield "query", (5, 142, 0)
    yield "query", (21, 170, 2)
    yield "replace", ((40, 0), (141, 0))
    yield "query", (21, 170, 2)
    yield "query", (5, 142, 0)
    yield "repeat", (141, long, 5)
    yield "replace", tuple((i, 2) for i in range(5, 142, 17))
    yield "query", (5, 142, 0)
    yield "clear", ()
    yield "repeat", (141, long, 5)
    yield "query", (5, 142, 0)
    yield "query", (0, 256, 4)


def compare(actual, expected, where):
    if expected is None:
        if actual is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if (type(actual) is not tuple or len(actual) != 2 or type(actual[0]) is not int
            or type(actual[1]) is not Opaque):
        raise AssertionError((where, "reply type"))
    values = actual[1].value
    if type(values) is not tuple or any(type(v) is not int for v in values):
        raise AssertionError((where, "metric type"))
    if (actual[0], values) != expected:
        raise AssertionError((where, "expected", expected, "received", (actual[0], values)))


def run(base, make, name, initial, commands):
    items = tuple(map(Opaque, initial))
    identity = Opaque((0, 0, 0, 0))
    args = (items, scan, join, identity)
    engines = (base(*args, width=17, states=8), make(base, *args, width=17, states=8))
    data = list(initial)
    counts = dict.fromkeys(("query", "repeat", "replace", "clear"), 0)
    saved = []
    for number, (op, params) in enumerate(commands, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for index, value in params:
                data[index] = value
            params = (tuple((index, Opaque(value)) for index, value in params),)
        elif op == "query":
            expected = measure(data, *params)
        elif op == "repeat":
            expected = copies(data, *params)
        for role, engine in zip(("base", "candidate"), engines):
            where = (name, number, role, op)
            actual = getattr(engine, op)(*params)
            compare(actual, expected, where)
            if expected is not None:
                saved.append((actual, expected, where))
    del engine, engines
    for actual, expected, where in saved:
        compare(actual, expected, where)
    if tuple(x.value for x in items) != initial:
        raise AssertionError("initial contents changed")
    print(name, "per engine", counts, "saved replies per engine", len(saved) // 2)


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("original_interval", original).Interval
    make = load("reviewed_candidate", candidate).make
    line = tuple(0 if j % 13 == 4 else 1 + int(j % 7 == 3) for j in range(97))
    run(base, make, "ordinary", line, ordinary())
    run(base, make, "adverse", (1,) * 141 + (0,) + (2,) * 114, adverse())


if __name__ == "__main__":
    main(argv[1], argv[2])
