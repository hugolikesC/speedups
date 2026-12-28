"""Differential checks for editable label layouts. Supply two reviewed modules."""
from collections import Counter
import importlib.util
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def reject(self, *args):
        raise AssertionError("unsupported operation on opaque value")

    __eq__ = __ne__ = __lt__ = __gt__ = __ge__ = __le__ = reject
    __setattr__ = __delattr__ = __bool__ = __reduce_ex__ = reject


def labels(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError("invalid scanner inputs")
    for i, label in enumerate(piece, offset):
        if type(label) is not Opaque:
            raise AssertionError("invalid label")
        yield i, label.value


def layout(piece, offset, used):
    trail = []
    for i, size in labels(piece, offset, used):
        if size:
            wrap = used + size > 40
            if wrap:
                used = 0
            trail.append((i, size, used, wrap))
            used += size
    return used, Opaque(tuple(trail)) if trail else None


def concatenate(left, right):
    if left is None or right is None:
        return left if right is None else right
    return Opaque(left.value + right.value)


def first_wide(piece, offset, state):
    for i, size in labels(piece, offset, state):
        if size >= 30:
            return 0, Opaque((i, size))
    return 0, None


def first(left, right):
    return right if left is None else left


def breaks(piece, offset, used):
    score = 0
    for i, size in labels(piece, offset, used):
        used += size
        if used > 40:
            score += i + 1
            used = size
    return used, score


def reference(view, widths, op, args):
    if op == "replace":
        for i, value in args[0]:
            widths[i] = value.value
        return None
    if op == "clear":
        return None
    a, b = args[:2]
    start = args[2] if len(args) > 2 else 0
    if view == "breaks" and op == "repeat":
        size = widths[a]
        if not size or b * size <= 40 - start:
            return start + b * size, 0
        remaining = b - (40 - start) // size
        full, last = divmod(remaining - 1, 40 // size)
        return size * (last + 1), (full + 1) * (a + 1)

    indices = range(a, b) if op == "query" else (a,) * b
    if view == "wide":
        return 0, next(((i, widths[i]) for i in indices if widths[i] >= 30), None)
    free = 40 - start
    placements = []
    for i in indices:
        size = widths[i]
        if size == 0:
            continue
        newline = size > free
        free = (40 if newline else free) - size
        placements.append((i, size, 40 - free - size, newline))
    if view == "breaks":
        return 40 - free, sum(i + 1 for i, _, _, new in placements if new)
    return 40 - free, tuple(placements) or None


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(view, reply, expected, context):
    plain = reply
    if type(reply) is tuple and len(reply) == 2 and view != "breaks":
        state, value = reply
        if value is not None and type(value) is not Opaque:
            raise AssertionError((context, "wrong contribution type", type(value)))
        if value is not None:
            if type(value.value) is not tuple:
                raise AssertionError((context, "wrong contribution payload"))
            plain = state, value.value
    if not exact(plain, expected):
        raise AssertionError((context, "expected", expected, "received", plain))


def edit(*pairs):
    return "replace", tuple((i, Opaque(size)) for i, size in pairs)


def ordinary(items):
    n = len(items)
    yield "query", 0, n
    yield "replace", ()
    yield "replace", ((5, items[5]),)
    for t in range(12):
        a, b = (4, 5) if t < 5 else (3, 6)
        yield edit((a, 0), (23, t + 1), (a, 2 * t + 3))
        yield "repeat", a, 17, 31
        yield "query", n, n, 40
        yield edit((58, 7 + t), (b, 40 - t))
        yield "repeat", b, 0, 40
        yield "query", 0, n, 12
        yield "query", 0, n, 12
        yield "query", 0, n, t
        yield "query", 1, 60, 10
    yield edit((4, 17))
    yield "query", 1, 60, 10
    yield "query", 0, n, 12
    # Position 32 lies in a cached gap. Invalidate through a partial query first.
    yield edit((32, 36))
    yield "query", 0, 16, 12
    yield "query", 0, n, 12
    yield "repeat", 32, 15, 1
    yield edit((32, 0))
    yield "clear",
    yield "repeat", 32, 15, 1
    yield "query", 0, n, 12


def masked(items):
    n = len(items)
    yield "query", 0, n
    # Edit a hidden winner, then remove the object that let repair stop early.
    for i, size in ((36, 39), (0, 1), (17, 31), (23, 32), (17, 4), (23, 7), (36, 0)):
        yield edit((i, size))
        yield "query", 0, n
        yield "query", 16, 32
        yield "query", 24, n
        yield "repeat", i, 23
    yield "clear",
    # Each batch touches half the blocks but just five individual positions.
    for t in range(6):
        positions = (0, 7, 15, 24, 36) if t < 3 else (1, 7, 15, 24, 36)
        yield edit(*((i, 30 if j == t else 2) for j, i in enumerate(positions)))
        yield "query", 0, n
        yield "query", 4, n
    yield edit((32, 40), (1, 33), (1, 0))
    yield "query", 0, n
    yield "query", 0, 32


def churn(items):
    n = len(items)
    for q in range(41):
        yield "query", 0, n, q
        yield "repeat", q, 9, 7
    for i in range(70):
        yield "query", i, i + 55, i % 41
    yield "repeat", 0, 9, 7
    yield "query", 0, 55, 0
    yield edit((33, 25))
    for q in (0, 32, 8, 40):
        yield "query", 0, n, q
    yield "clear",
    yield "query", 0, n, 40


def long_runs(items):
    for size in (1, 3, 17, 40, 0):
        yield edit((2, 6), (2, size))
        for q in (0, 39, 40):
            for count in (0, 1, 17, 2**48 + 9, 2**63 - 1):
                yield "repeat", 2, count, q
        yield "query", 0, len(items), 23
    yield "clear",
    yield "repeat", 2, 2**63 - 1


def exercise(base, make, case, widths, width, view, scan, join, identity, states):
    items = tuple(map(Opaque, widths))
    args = (items, scan, join, identity)
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    counts = Counter()
    saved = []
    for step, (op, *params) in enumerate(case(items), 1):
        counts[op] += 1
        expected = reference(view, widths, op, params)
        for who, engine in zip(("original", "candidate"), engines):
            context = case.__name__, step, op, who
            try:
                reply = getattr(engine, op)(*params)
            except Exception as exc:
                raise AssertionError((context, "unexpected exception")) from exc
            verify(view, reply, expected, context)
            if expected is not None:
                saved.append((reply, expected, context))
    del engines, engine
    for reply, expected, context in saved:
        verify(view, reply, expected, ("retained", context))
    print(case.__name__, sum(counts.values()), dict(counts), "saved replies", len(saved))
    return counts


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("interval", original).Interval
    make = load("candidate", candidate).make
    total = Counter()
    for case, data, width, spec in (
        (ordinary, [(i * 7) % 19 for i in range(61)], 5, ("layout", layout, concatenate, None, 41)),
        (masked, [30] + [3] * 35 + [31], 4, ("wide", first_wide, first, None, 1)),
        (churn, [1] * 42 + [7] * 87, 1, ("layout", layout, concatenate, None, 41)),
        (long_runs, [7, 23, 1, 4], 2, ("breaks", breaks, int.__add__, 0, 41)),
    ):
        total.update(exercise(base, make, case, data, width, *spec))
    print("PASS", sum(total.values()), "calls per engine", dict(total))
    print("Finite valid traces only. Internal cache release and cost are unmeasured.")


if __name__ == "__main__":
    main(*sys.argv[1:])
