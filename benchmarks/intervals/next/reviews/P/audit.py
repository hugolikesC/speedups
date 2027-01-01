"""Compare two interval modules with a direct rotary label-line specification."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


PREVIEW = 13
FEED = -1
# Nine carousel slots followed by two groups of feeder positions.
ROUTES = (1, 2, 3, 4, 5, 6, 7, 8, 0, 8, 9, 10, 11, 12, 13, 14, 15,
          2, 5, 11, 12, 13, 14, 15, 16)
MAXIMUM = (1 << 63) - 1


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden
    __bool__ = __iter__ = __len__ = __getitem__ = __repr__ = __reduce__ = forbidden


def callbacks(per_sheet):
    blank = Opaque((0, ()))

    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("scanner requires a nonempty tuple")
        preview = []
        printed = 0
        for i, item in enumerate(piece, offset):
            route, design = item.payload
            if design:
                printed += 1
                if printed <= PREVIEW:
                    preview.append((i, state, design))
            state = route[state]
        report = Opaque((printed % per_sheet, tuple(preview))) if printed else blank
        return state, report

    def join(a, b):
        x, left = a.payload
        y, right = b.payload
        result = (x + y) % per_sheet, (left + right)[:PREVIEW]
        if result == a.payload:
            return a
        if result == b.payload:
            return b
        return Opaque(result)

    return scan, join, blank


def advance(state, move, n, slots):
    """Direct mechanics. The auxiliary feeders reach the ring in at most nine steps."""
    if move != FEED:
        return (state + move * n) % slots
    if n and state >= 17:
        state = (2, 5)[state - 17] if state <= 18 else state - 8
        n -= 1
    if state >= 9:
        taken = min(n, state - 8)
        state -= taken
        n -= taken
    return (state + n) % 9 if n else state


def oracle(data, slots, per_sheet, op, a, b, state=0):
    # Plain commands, no scanner, join, state-transition table or power cache.
    if op == "repeat":
        move, design = data[a]
        count = b if design else 0
        show = tuple((a, advance(state, move, j, slots), design)
                     for j in range(min(count, PREVIEW)))
        return advance(state, move, b, slots), (count % per_sheet, show)
    count, show = 0, []
    for pos in range(a, b):
        move, design = data[pos]
        if design:
            count += 1
            if len(show) < PREVIEW:
                show.append((pos, state, design))
        state = advance(state, move, 1, slots)
    return state, (count % per_sheet, tuple(show))


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(map(exact, x, y))
    return x == y


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((where, "expected plain pair with an opaque report"))
    actual = reply[0], reply[1].payload
    if not exact(actual, expected):
        raise AssertionError((where, "expected", expected, "received", actual))


def exercise(base, make, label, data, slots, per_sheet, width, stream):
    pool = {}

    def wrap(item):
        if item not in pool:
            move, design = item
            route = ROUTES if move == FEED else tuple((i + move) % slots for i in range(slots))
            pool[item] = Opaque((route, design))
        return pool[item]

    items = tuple(map(wrap, data))
    ops = callbacks(per_sheet)
    left = base(items, *ops, width=width, states=slots)
    right = make(base, items, *ops, width=width, states=slots)
    live = list(data)
    counts, saved = Counter(), []
    for seq, (op, *args) in enumerate(stream, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            edits = args[0]
            for i, item in edits:
                live[i] = item
            args = (tuple((i, wrap(item)) for i, item in edits),)
        elif op != "clear":
            expected = oracle(live, slots, per_sheet, op, *args)
        for name, engine in (("reference", left), ("candidate", right)):
            where = label, seq, op, name
            try:
                reply = getattr(engine, op)(*args)
            except Exception as error:
                raise AssertionError((where, "unexpected exception")) from error
            verify(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    for reply, expected, where in saved:
        verify(reply, expected, ("retained", where))
    print(label, dict(counts), "retained pairs per engine", len(saved) // 2)
    return sum(counts.values())


def ordinary():
    rng = Random(1)
    data = [(rng.randrange(5), rng.randrange(7)) for _ in range(83)]
    data[11:14] = [(1, 1), (0, 0), (0, 0)]
    events = [("query", 14, 44, 3), ("query", 12, 46, 3), ("query", 11, 47, 3),
              ("query", 0, 0), ("repeat", 55, 0, 9), ("replace", ())]
    for j in range(16):
        lo = rng.randrange(20)
        hi = rng.randrange(48, 84)
        pos, state = rng.randrange(83), rng.randrange(17)
        events += [("query", lo, hi, state), ("repeat", pos, 1 + 7 * j, state),
                   ("replace", ((pos, (1, 2)), (pos, (j % 5, j % 7)))),
                   ("query", lo, hi, state), ("repeat", pos, 49 + j, state),
                   ("query", 0, len(data))]
        if j in (6, 13):
            events.append(("clear",))
    return "Ordinary", data, 17, 7, 6, events


def rotating():
    data = [(i % 5, (i % 7 + 1) if i < 54 else 0) for i in range(139)]
    data[7] = FEED, 3
    events = [("query", 3, 134)]
    # The silent right subtree can retain both operands while its exit changes.
    for i in range(1, 13):
        events += [("replace", ((127, (i, 0)),)), ("query", 3, 134),
                   ("query", 3, 134, i)]
    # Discover a cycle from the middle, then join it at several rotations
    # and through an already known approach. A full turn prints nine labels.
    counts = (MAXIMUM, 0, 1, 2, 5, 6, 7, 8, 9, 10, 17, 18, 63, 64, 71, 72, 73,
              135, 144, (1 << 54) + 57)
    for s in (4, 24, 23, 18, 17, 8, 6):
        events.extend(("repeat", 7, n, s) for n in counts)
    events.extend(("repeat", 7, 100 + i, 24) for i in range(260))
    events.extend(("repeat", i, 11, 2) for i in range(139))
    events += [("repeat", 7, MAXIMUM, 23),
               ("replace", ((7, (0, 0)), (7, (FEED, 3)), (7, (6, 4)))),
               ("repeat", 7, MAXIMUM, 23)]
    # For 24 labels per sheet, powers of a nine-print turn stabilize.
    # The new 25-print turn never does. Exercise both dense and sparse digits.
    for turns in ((1 << 56) - 1, (1 << 58) + (1 << 21) + 69, 17, 257):
        events.extend(("repeat", 7, 25 * turns + 9, s) for s in (23, 3, 24))
    events += [("clear",), ("repeat", 7, MAXIMUM, 23)]
    # Both endpoints vary around the same cut. Rotations keep states distinct.
    events.extend(("query", i, i + 84, s) for s in range(15) for i in range(36))
    events += [("query", 0, 84), ("replace", ((66, (6, 7)),)),
               ("query", 0, 84), ("query", 67, 67, 24)]
    return "Adversarial rotation", data, 25, 24, 4, events


def occluded():
    # Seventeen pages from a nonzero offset, with a clipped last page.
    data = [(0, i % 5 + 1) for i in range(151)]
    request = "query", 3, 136
    events = [request, ("replace", ((132, (0, 7)),)), request]
    for j in range(6):
        start = 3 + j * 16
        events += [("replace", ((start + 17, (0, 12)), (start + 28, (0, 13)))), request,
                   ("replace", tuple((i, (0, 0)) for i in range(start, start + 16))), request]
    # Pending edits reach nine distinct pages on the second batch.
    events += [("replace", tuple((3 + 8 * j, (0, 9)) for j in range(8))),
               ("replace", ((67, (0, 13)), (67, (0, 9)), (144, (0, 4)))),
               request, ("query", 3, 137), ("clear",), request, ("repeat", 133, 42)]
    events.extend(("query", i, 91 + i) for i in range(56))
    return "Adversarial hidden edits", data, 1, 8, 8, events


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("Supply the reviewed interval.py followed by candidate.py")
    base = load("reference", argv[1]).Interval
    make = load("subject", argv[2]).make
    total = sum(exercise(base, make, *case()) for case in (ordinary, rotating, occluded))
    print("Passed", total, "operations per engine plus retained reply checks.")
