"""Ordered layout checks. Arguments are the reviewed interval and candidate paths."""

import importlib.util
from random import Random
import sys


class Opaque:
    """Immutable run or report. Only the application can interpret its fields."""
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("unsupported operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __bool__ = __iter__ = forbidden
    __setattr__ = __delattr__ = __repr__ = forbidden


def scanner(columns):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is type(state) is int
        size = ink = moment = breaks = 0
        first = last = None
        for pos, run in enumerate(piece, offset):
            width, shade = run.fields
            if width is None:  # complete the line, even if it starts empty
                width = columns - state
            mass = width * shade
            moment += mass * size + mass * (width-1) // 2
            ink += mass
            size += width
            wraps, state = divmod(state + width, columns)
            if wraps:
                breaks += wraps
                if first is None:
                    first = (pos, wraps == 1 and state == 0)
                last = (pos, state == 0)
        if size == 0:
            return state, None
        return state, Opaque(size, ink, moment, breaks, first, last)
    return scan


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, i, m, k, f, g = a.fields
    r, j, p, t, u, v = b.fields
    return Opaque(n+r, i+j, m+p+n*j, k+t, f if k else u, v if t else g)


def layout(rows, columns, lo, hi, state=0):
    # Expand the printed cells, then pick the ones at the end of each line.
    cells = []
    for index in range(lo, hi):
        size, shade = rows[index].fields
        if size is None:
            size = columns - (state + len(cells)) % columns
        cells.extend((shade, index, j == size) for j in range(1, size+1))
    if not cells:
        return state, None
    stops = cells[columns-1-state::columns]
    ink = sum(cell[0] for cell in cells)
    moment = sum(i * cell[0] for i, cell in enumerate(cells))
    first = stops[0][1:] if stops else None
    last = stops[-1][1:] if stops else None
    return (state + len(cells)) % columns, (len(cells), ink, moment, len(stops), first, last)


def uniform(rows, columns, index, count, state=0):
    # The strip is a single color and every run has the same source index.
    if not count:
        return state, None
    width, shade = rows[index].fields
    if width == 0:
        return state, None
    if width is None:
        n = count*columns - state
        return 0, (n, n*shade, n*(n-1)*shade//2, count, (index, True), (index, True))
    n = width * count
    ends, col = divmod(state + n, columns)
    first = (index, (columns-state) % width == 0) if ends else None
    last = (index, (n-col) % width == 0) if ends else None
    return col, (n, n*shade, n*(n-1)*shade//2, ends, first, last)


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            exact(x, y) for x, y in zip(actual, expected))
    return actual == expected


def verify(answer, expected, where):
    if expected is None:
        if answer is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if type(answer) is not tuple or len(answer) != 2:
        raise AssertionError((where, "invalid return pair"))
    state, value = answer
    if value is not None and type(value) is not Opaque:
        raise AssertionError((where, "invalid report type"))
    got = state, None if value is None else value.fields
    if not exact(got, expected):
        raise AssertionError((where, "expected", expected, "got", got))


def replay(base, make, name, items, columns, width, operations):
    scan = scanner(columns)
    ref = base(items, scan, join, None, states=columns, width=width)
    trial = make(base, items, scan, join, None, states=columns, width=width)
    rows = list(items)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, (op, *args) in enumerate(operations, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for pos, value in args[0]:
                rows[pos] = value
        elif op == "query":
            expected = layout(rows, columns, *args)
        elif op == "repeat":
            expected = uniform(rows, columns, *args)
        for kind, engine in (("base", ref), ("candidate", trial)):
            where = (name, step, op, kind)
            try:
                answer = getattr(engine, op)(*args)
            except Exception as exc:
                raise AssertionError((where, "unexpected exception")) from exc
            verify(answer, expected, where)
            if expected is not None:
                saved.append((answer, expected, where))
    del engine, trial, ref
    for answer, expected, where in saved:
        verify(answer, expected, ("retained", where))
    print(name, counts, "retained", len(saved))


def ordinary(n):
    draw = Random(1).random
    yield "query", 0, n
    yield "replace", ()
    for i in range(24):
        pos = 28 + int(7*draw())
        yield "repeat", pos, 5+i, i % 13
        yield "replace", ((pos, Opaque(1+int(7*draw()), int(10*draw()))),)
        yield "query", pos-3, pos+4, 12
        yield "query", 0, n, i % 13
        yield "query", 0, n, 0
        yield "repeat", pos, 5+i, i % 13
        if i in (11, 20):
            yield "clear",
    yield "query", 0, n, 7
    yield "query", n, n, 12


def pressure(n):
    # Twelve nonzero entry states compete for the small side caches.
    yield "replace", ((31, Opaque(5, 0)),)
    for q in range(13):
        yield "query", 0, n, q
    # Every width is coprime to 13. Each long run reaches all 13 states.
    for i in range(n):
        yield "repeat", i, 31, i % 13
    for i in (0, 31, n-1):
        yield "repeat", i, 2**63-1, 12
        yield "replace", ((i, Opaque(12, 7)), (i, Opaque(2, 3)))
        yield "repeat", i, 2**63-1, 12
        yield "query", 0, n, 12
    # Disjoint incoming states share tree positions. Clip the final leaf.
    for q in range(13):
        yield "query", 2, n-1, q
        yield "query", 7, n, 12-q
    yield "clear",
    yield "query", 0, n


def refinement(items):
    n, p = len(items), 23
    for color in (1, 3, 7):
        yield "replace", ((p, Opaque(2, color)),)
        yield "query", 0, n
    # Expel an exact answer without making any further edits.
    for count in range(257):
        yield "repeat", p, count
    yield "query", 0, n
    # Several batches before the next whole query. Only the middle one
    # touches a neighbor within the same block.
    for i in (p, p-1, p):
        yield "replace", ((i, Opaque(7, i)),)
        yield "query", p-2, p+1
    yield "query", 0, n
    yield "replace", ((0, items[0]), (0, Opaque(2, 7)), (0, items[0]))
    yield "query", 0, n
    yield "replace", ((n-1, Opaque(1, 5)), (5, Opaque(3, 9)))
    yield "query", n-1, n
    yield "query", 1, n-1
    yield "query", 0, n
    yield "replace", tuple((i, Opaque(2, i)) for i in range(0, n, 5))
    yield "replace", ((p, Opaque(3, 4)),)
    yield "query", 0, 3
    yield "query", 0, n
    yield "clear",
    yield "query", 0, n


def formatting(n):
    # Change an ordinary bar into a silent marker, a forced line break,
    # and back. A line break sends all incoming columns to column zero.
    p = 20
    for marker in (Opaque(5, 2), Opaque(0, 0), Opaque(None, 0), Opaque(1, 9)):
        yield "replace", tuple((i, marker) for i in range(p-4, p+1))
        for q in (0, 1, 6, 2, 5):
            yield "query", p-4, p+1, q
            yield "query", 0, n, q
            yield "repeat", p, 2**63-1, q
    yield "clear",
    yield "query", 0, n


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("interval_reference", original).Interval
    make = load("interval_candidate", candidate).make
    draw = Random(2).random
    rows = tuple(Opaque(1+int(7*draw()), int(16*draw())) for _ in range(85))
    replay(base, make, "ordinary", rows, 13, 7, ordinary(len(rows)))
    replay(base, make, "pressure", rows, 13, 7, pressure(len(rows)))
    replay(base, make, "refinement", rows[:51], 1, 5, refinement(rows[:51]))
    replay(base, make, "formatting", rows[:43], 7, 5, formatting(43))
    replay(base, make, "empty", (), 1, 1, (("query", 0, 0), ("replace", ()), ("clear",)))
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
