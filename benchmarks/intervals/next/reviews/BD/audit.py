"""Usage: python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY"""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("attempt to inspect an opaque value")

    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = forbidden
    __bool__ = __iter__ = __len__ = __repr__ = __setattr__ = __delattr__ = forbidden


def layout(columns):
    # A token is a word width, a hard break (0), or a hidden placeholder (-1).
    def scan(piece, offset, state):
        trace = []
        for i, token in enumerate(piece, offset):
            size = token.value
            if size < 0:
                continue
            end = state + (1 if state else 0) + size
            broke = size == 0 or (columns > 0 and end > columns)
            trace.append((i, size, state, broke))
            state = (size if broke else end) if columns else 0
        return state, Opaque(tuple(trace)) if trace else None

    def join(a, b):
        if a is None:
            return b
        if b is None:
            return a
        return Opaque(a.value + b.value)

    def oracle(data, op, a, b, state):
        result = []
        positions = range(a, b) if op == "query" else (a,) * b
        for i in positions:
            width = data[i]
            if width == -1:
                continue
            before = state
            if width == 0 or columns == 0:
                state, newline = 0, width == 0
            elif state == 0:
                state, newline = width, False
            elif columns - state > width:
                state, newline = state + width + 1, False
            else:
                state, newline = width, True
            result.append((i, width, before, newline))
        return state, tuple(result) or None

    return scan, join, None, oracle


def counter_policy(states):
    # At the end of a sequence the counter returns to the item's restart mark.
    def scan(piece, offset, state):
        total = moment = 0
        for j, token in enumerate(piece):
            cost = 1 + offset + j + 100 * token.value + state
            total += cost
            moment += (j + 1) * cost
            state = state + 1 if state + 1 < states else token.value
        return state, Opaque((len(piece), total, moment))

    def join(a, b):
        n, x, u = a.value
        m, y, v = b.value
        return Opaque((n + m, x + y, u + v + n * y))

    def moment(xs):
        return sum(j * x for j, x in enumerate(xs, 1))

    def oracle(data, op, a, b, state):
        if op == "query":
            costs = []
            for i in range(a, b):
                costs.append(100 * data[i] + state + i + 1)
                state = (state + 1) % states if state != states - 1 else data[i]
            return state, (b - a, sum(costs), moment(costs))

        # Closed form from the known counter policy, without the evaluator's
        # decomposition, anchor choice, power table or cached products.
        mark = data[a]
        base = 100 * mark + a + 1
        head = min(b, states - state)
        lead = range(base + state, base + state + head)
        cycle = range(base + mark, base + states)
        laps, rem = divmod(b - head, len(cycle))
        tail = cycle[:rem]
        end = state + head if state + head < states else mark + rem
        total = sum(lead) + laps * sum(cycle) + sum(tail)
        offsets = head * laps + len(cycle) * (laps * (laps - 1) // 2)
        weighted = (moment(lead) + laps * moment(cycle) + offsets * sum(cycle)
                    + (b - rem) * sum(tail) + moment(tail))
        return end, (b, total, weighted)

    return scan, join, Opaque((0, 0, 0)), oracle


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def compare(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if type(reply) is not tuple or len(reply) != 2:
        raise AssertionError((where, "expected a plain pair"))
    state, contribution = reply
    if contribution is not None and type(contribution) is not Opaque:
        raise AssertionError((where, "unexpected contribution type"))
    decoded = state, None if contribution is None else contribution.value
    if not exact(decoded, expected):
        raise AssertionError((where, "expected", expected, "got", decoded))


def exercise(base, make, name, values, states, width, policy, stream):
    scan, join, identity, oracle = policy
    # Share identical tokens across positions. Absolute offsets still matter.
    pool = {v: Opaque(v) for v in range(-1, 66)}
    items = tuple(pool[v] for v in values)
    model = list(values)
    engines = (base(items, scan, join, identity, width=width, states=states),
               make(base, items, scan, join, identity, width=width, states=states))
    saved, counts = [], Counter()
    for step, (op, *args) in enumerate(stream):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, v in args[0]:
                model[i] = v
            args = (tuple((i, pool[v]) for i, v in args[0]),)
        elif op != "clear":
            expected = oracle(model, op, *args)
        for role, engine in zip(("base", "candidate"), engines):
            where = name, step, role, op
            try:
                answer = getattr(engine, op)(*args)
            except Exception as exc:
                raise AssertionError((where, "exception", type(exc).__name__)) from exc
            compare(answer, expected, where)
            if expected is not None:
                saved.append((answer, expected, where))
    del engine, engines
    for answer, expected, where in saved:
        compare(answer, expected, where + ("saved",))
    print(name, "operations", sum(counts.values()), dict(counts))
    return sum(counts.values())


def editing():
    yield "query", 0, 0, 7
    yield "query", 0, 53, 0
    yield "query", 1, 51, 4
    yield "query", 0, 6, 1
    yield "repeat", 0, 31, 8
    for j in range(8):
        p = 6 + 5 * j
        yield "query", j, 52 - j, j
        yield "repeat", p, 11 + j, j + 1
        yield "replace", ((p, 0), (p, j % 6 + 1), (p + 1, -1))
        yield "query", j, 52 - j, j
        yield "query", j + 1, 52 - j, (j + 4) % 11
        yield "repeat", p, 11 + j, j + 1
        yield "query", 3, 51, 5
        if j in (2, 6):
            yield "clear",
    yield "replace", ()
    yield "query", 0, 53, 0
    yield "repeat", 52, 0, 9


def overlapping():
    # Both sides of three cuts. Refill leaves by partial reads before asking
    # the whole tree to update its ancestors, including the short final leaf.
    windows = ((0, 48), (1, 50), (2, 51), (3, 24), (6, 39), (2, 45))
    yield "query", 0, 53, 0
    for lo, hi in windows:
        yield "query", lo, hi, 0
    for i in (23, 24, 47, 48, 11, 12, 1, 52):
        yield "repeat", i, 13, 0
        yield "replace", ((i, 6), (i, i % 5 + 1), (i, i % 5 + 1))
        for lo, hi in windows:
            yield "query", lo, hi, 0
        yield "repeat", i, 13, 0
        yield "query", 0, 53, 0
        yield "query", 0, 53, 0
    for start in (0, 12, 24):
        yield "replace", tuple((j, 7) for j in range(start, start + 12, 3))
        yield "query", 1, 51, 0
    yield "query", 0, 53, 0
    yield "clear",
    yield "query", 1, 51, 0


def eviction():
    # Exceed the exact-range cache before a new edit inside a blank run.
    for hi in range(1, 24):
        for lo in range(hi):
            yield "query", lo, hi, 0
    yield "query", 0, 6, 0
    yield "replace", ((2, 3), (22, -1))
    yield "query", 0, 6, 0
    yield "query", 0, 23, 0
    yield "query", 1, 22, 0


def phases(n):
    big = (1 << 63) - 1
    # Start the first cycle two phases beyond the restart mark. A later
    # path enters a known route, but some requests stop before its anchor.
    yield "repeat", 3, big, n - 3
    for start in (n - 10, n - 5, n - 1, 0):
        for length in (0, 1, 4, 5, 6, 7, 8, 16, 17, 255, 256, big - 1):
            yield "repeat", 3, length, start
    for laps in range(120, 254):
        yield "repeat", 3, 5 * laps + 2, n - 3
    yield "repeat", 3, big, n - 3
    # No cycle or known route before these growing requests terminate.
    if n == 65:
        for length in range(2, 60):
            yield "repeat", 12, length, 0
    yield "query", 2, 65, n - 1
    yield "replace", ((3, 0), (3, n - 1))
    yield "repeat", 3, big, n - 3
    for i in range(66):
        yield "repeat", i, 1, n - 1
    yield "repeat", 3, big, n - 3
    yield "clear",
    yield "repeat", 3, big, n - 3
    yield "query", 2, 65, n - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("original", original).Interval
    make = load("candidate", candidate).make
    values = (-1,) * 6 + tuple((i * 5 + 2) % 8 for i in range(47))
    total = 0
    for cols in (15, 16):
        total += exercise(base, make, f"layout-{cols}", values, cols + 1, 3,
                          layout(cols), editing())
    total += exercise(base, make, "overlap", values, 1, 3, layout(0), overlapping())
    total += exercise(base, make, "eviction", values[:23], 1, 1, layout(0), eviction())
    for n in (64, 65):
        total += exercise(base, make, f"counter-{n}", (n - 5,) * 66, n, 4,
                          counter_policy(n), phases(n))
    print("PASS", total, "operations per engine. Saved replies rechecked separately.")
    print("Finite examples only. Long transient prefixes can require repeated joins.")


if __name__ == "__main__":
    main(*sys.argv[1:])
