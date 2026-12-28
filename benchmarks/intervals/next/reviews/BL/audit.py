"""Check two ordered evaluators on a print-layout preview workload."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def blocked(self, *args):
        raise AssertionError("opaque object inspected or changed")

    __eq__ = __bool__ = __setattr__ = __delattr__ = __repr__ = blocked


# All test arrays fit in the two previews together. Very long repeats retain
# exact counts and just their first and last 34 movements.
KEEP = 34
N = 67


def callbacks(columns):
    tab = min(4, columns)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is int
        assert type(state) is int and 0 <= state < columns
        records = []
        feeds = 0
        for i, box in enumerate(piece, offset):
            before, code = state, box.value
            if code < 0:
                turn, state = 1, 0
            else:
                advance = code or (tab - state % tab)
                turn, state = divmod(state + advance, columns)
            feeds += turn
            records.append((i, code, before, state, turn))
        trace = tuple(records)
        return state, Box((len(trace), feeds, trace[:KEEP], trace[-KEEP:]))

    def join(left, right):
        n, x, head, tail = left.value
        m, y, more, last = right.value
        return Box((n + m, x + y, (head + more)[:KEEP], (tail + last)[-KEEP:]))

    return scan, join, Box((0, 0, (), ()))


def position(code, q, n, columns):
    """Column and total line feeds after n identical commands, by arithmetic."""
    if not n:
        return q, 0
    if code == -1:
        return 0, n
    if code == 0:
        # There are three tab stops per 12-column row, one on the narrow roll.
        if columns == 1:
            return 0, n
        stops = q // 4 + n
        return 4 * (stops % 3), stops // 3
    distance = q + n * code
    return distance % columns, distance // columns


def expected(items, op, args, columns):
    start, end, q = args
    if op == "query":
        rows = []
        total = 0
        for i in range(start, end):
            after, lines = position(items[i], q, 1, columns)
            rows.append((i, items[i], q, after, lines))
            total += lines
            q = after
        return q, (len(rows), total, tuple(rows[:KEEP]), tuple(rows[-KEEP:]))

    code, length = items[start], end

    def record(t):
        before, a = position(code, q, t, columns)
        after, b = position(code, q, t + 1, columns)
        return start, code, before, after, b - a

    final, total = position(code, q, length, columns)
    head = tuple(record(t) for t in range(min(KEEP, length)))
    tail = tuple(record(t) for t in range(max(0, length - KEEP), length))
    return final, (length, total, head, tail)


def ordinary():
    rng = Random(1)
    yield "query", 0, 0, 7
    yield "replace", ()
    for turn in range(36):
        i = rng.randrange(N)
        if turn % 9 == 0:
            yield "clear",
        yield "query", max(i - 12, 0), min(i + 7, N), rng.randrange(12)
        yield "repeat", i, rng.randrange(22), rng.randrange(12)
        if turn % 3 == 0:
            yield "replace", ((i, rng.randrange(-1, 9)),)
        yield "query", 0, N, turn % 12


def routes():
    # Discover the tab cycle from a stem. Other starts enter it at different
    # places. Then invalidate that position and form a longer cycle.
    big = (1 << 63) - 1
    for code in (0, 1, 4, -1):
        yield "replace", ((17, 7), (17, code))
        for q in (5, 9, 1, 4, 0, 8, 11):
            for n in (12, 0, 1, 2, 3, 7, 11, 13, big):
                yield "repeat", 17, n, q
        yield "query", 13, 26, 5
    yield "clear",
    for q in range(12):
        yield "query", 0, N, q
    yield "replace", ((N - 1, 8),)
    for q in reversed(range(12)):
        yield "query", 1, N, q
    for i in range(N):
        yield "repeat", i, 23, i % 12
    for count in range(2, 260):
        yield "repeat", 0, count, 7
    yield "repeat", 0, 2, 7
    yield "replace", ((0, 0),)
    yield "repeat", 0, big, 7


def patches():
    # Cross the exact range cache limit before invalidating partial summaries.
    for lo in range(18):
        for hi in range(39, N + 1):
            yield "query", lo, hi, 0
    yield "query", 0, 39, 0
    for i in (0, 19, N - 1):
        for step in range(6):
            batch = ((i, step + 1),)
            if step >= 3:
                batch = ((i, -1), (i - i % 6, 3), (i, step + 1))
            yield "replace", batch
            yield "query", 0, N, 0
            yield "query", 1, N - 1, 0
            yield "repeat", i, 4, 0
    yield "replace", tuple((i, 0) for i in range(0, N, 6))
    yield "query", 1, N, 0
    yield "query", 0, N, 0
    yield "clear",
    yield "query", 2, N, 0
    yield "query", N, N, 0


def exact(value, target):
    if type(value) is not type(target):
        return False
    if type(target) is tuple:
        return len(value) == len(target) and all(exact(a, b) for a, b in zip(value, target))
    return value == target


def check(reply, wanted, context):
    if wanted is None:
        if reply is not None:
            raise AssertionError((context, "expected None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Box:
        raise AssertionError((context, "wrong reply shape"))
    got = reply[0], reply[1].value
    if not exact(got, wanted):
        raise AssertionError((context, "expected", wanted, "received", got))


def exercise(base, candidate, name, columns, events):
    raw = [(i * 5) % 11 - 1 for i in range(N)]
    original = tuple(Box(x) for x in raw)
    args = original, *callbacks(columns)
    engines = (base(*args, width=6, states=columns),
               candidate.make(base, *args, width=6, states=columns))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for number, (op, *params) in enumerate(events):
        counts[op] += 1
        if op == "replace":
            edits, = params
            for i, code in edits:
                raw[i] = code
            call = (tuple((i, Box(code)) for i, code in edits),)
            want = None
        else:
            call = params
            want = None if op == "clear" else expected(raw, op, params, columns)
        for which, engine in zip(("original", "candidate"), engines):
            context = name, number, op, params, which
            try:
                reply = getattr(engine, op)(*call)
            except Exception as error:
                raise AssertionError((context, type(error).__name__)) from error
            check(reply, want, context)
            if want is not None:
                saved.append((reply, want, context))
    del engines, engine
    for reply, want, context in saved:
        check(reply, want, context)
    print(name, "per evaluator", counts, "retained replies checked", len(saved))


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original_path, candidate_path):
    base = load("interval", original_path).Interval
    candidate = load("candidate", candidate_path)
    exercise(base, candidate, "ordinary", 12, ordinary())
    exercise(base, candidate, "routes", 12, routes())
    exercise(base, candidate, "patches", 1, patches())
    print("PASS. Huge repeats check counts and boundary previews only.")


if __name__ == "__main__":
    main(*sys.argv[1:])
