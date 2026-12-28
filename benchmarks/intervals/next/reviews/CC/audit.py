"""Run with the reviewed interval.py and candidate.py paths, in that order."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def reject(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __setattr__ = __delattr__ = __bool__ = __eq__ = __lt__ = __repr__ = reject


# Number of scheduled loads on each weekday. Each rule maps the current
# handling mode to a new mode and a signed carton change per load.
LOADS = (2, 3, 2, 4, 5, 1, 1)


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("invalid scan piece")
    balance = exposure = 0
    for day, rule in enumerate(piece, offset):
        state, change = rule.data[state]
        balance += LOADS[day % 7] * change
        exposure += balance
    return state, Opaque((len(piece), balance, exposure))


def join(left, right):
    n, x, a = left.data
    m, y, b = right.data
    return Opaque((n + m, x + y, a + b + m*x))


def expected(rules, first, n, stride, state, period=0):
    """Weight each movement by how many end-of-day totals include it."""
    balance = exposure = 0
    # Only the huge repeated-day examples have a specified cycle length.
    prefix = 19 if period else n
    for i in range(prefix):
        day = first + stride*i
        state, rate = rules[day][state]
        change = rate * LOADS[day % 7]
        balance += change
        exposure += (n-i) * change
    if period:
        day = first
        laps, tail = divmod(n - prefix, period)
        begin = state
        for j in range(period):
            if j == tail:
                finish = state
            state, rate = rules[day][state]
            count = laps + int(j < tail)
            change = rate * LOADS[day % 7]
            balance += count * change
            weights = count * (n - prefix - j) - period * count * (count-1) // 2
            exposure += weights * change
        if state != begin:
            raise AssertionError("fixture does not have its declared period")
        state = finish
    return state, (n, balance, exposure)


def check(reply, want, where):
    if want is None:
        if reply is not None:
            raise AssertionError((where, "expected None"))
        return
    if (type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int
            or type(reply[1]) is not Opaque):
        raise AssertionError((where, "reply type or shape"))
    values = reply[1].data
    if type(values) is not tuple or any(type(x) is not int for x in values):
        raise AssertionError((where, "summary type"))
    if (reply[0], values) != want:
        raise AssertionError((where, "expected", want, "received", (reply[0], values)))


def replay(base, factory, name, rules, width, events):
    data = tuple(map(Opaque, rules))
    identity = Opaque((0, 0, 0))
    options = dict(width=width, states=len(rules[0]))
    engines = (base(data, scan, join, identity, **options),
               factory(base, data, scan, join, identity, **options))
    current = list(rules)
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (op, args, period) in enumerate(events):
        counts[op] += 1
        want = None
        if op == "query":
            lo, hi, state = args
            want = expected(current, lo, hi-lo, 1, state)
        elif op == "repeat":
            day, n, state = args
            want = expected(current, day, n, 0, state, period)
        elif op == "replace":
            for i, value in args[0]:
                current[i] = value
            args = (tuple((i, Opaque(x)) for i, x in args[0]),)
        for engine, side in zip(engines, ("original", "candidate")):
            where = name, step, side, op
            reply = getattr(engine, op)(*args)
            check(reply, want, where)
            if want is not None:
                saved.append((reply, want, where))
    del engines, engine
    for reply, want, where in saved:
        check(reply, want, where)
    print(name, counts, "retained replies", len(saved))


def ordinary():
    # Three distinct edge alignments at one split allow a row to be built.
    # Then change the last left item, first right item and clipped last leaf.
    yield "query", (0, 103, 0), 0
    for day in (47, 48, 102, 36, 60, 0):
        for l in (10, 11, 12):
            for r in (84, 85, 86):
                yield "query", (l, r, 0), 0
        yield "repeat", (day, 17, 0), 0
        yield "replace", (((day, ((0, -9),)), (day, ((0, day+5),))),), 0
        yield "query", (0, 103, 0), 0
        yield "query", (day, day, 0), 0
        yield "query", (day, day+1, 0), 0
        yield "repeat", (day, 17, 0), 0
    edits = tuple((i, ((0, -i),)) for i in range(0, 103, 12))
    yield "replace", (edits,), 0
    yield "query", (0, 103, 0), 0
    yield "clear", (), 0
    yield "query", (0, 103, 0), 0


def adversarial(table, ring):
    # The first run learns a seven-cycle. New tails enter either a cached
    # branch or a different phase of that cycle. Switch the anchor after clear.
    for start in (0, 11):
        yield "clear", (), 0
        for s in (start, 17, 15, 8, 18, 3, 10, 14, 16, 1):
            for n in (19, 18, 0, 1, 20, 25, 31, 32, 43, 63):
                yield "repeat", (4, n, s), 0
            yield "repeat", (4, 2**63-1, s), 7
            yield "query", (1, 15, s), 0
    yield "repeat", (9, 2**63-1, 17), 7
    yield "replace", (((4, table), (4, ring)),), 0
    yield "query", (1, 15, 17), 0
    # More distinct calls than the exact repetition cache can retain.
    for s in range(19):
        for count in range(1, 30):
            yield "repeat", (4, count, s), 0
    for s in (0, 11, 17):
        yield "repeat", (4, 2**63-1, s), 19
        yield "repeat", (9, 2**63-1, s), 7
    yield "replace", ((),), 0
    yield "replace", (((4, ring), (4, table)),), 0
    yield "repeat", (4, 2**63-1, 17), 7
    yield "clear", (), 0
    yield "repeat", (4, 2**63-1, 17), 7


def main(base_path, candidate_path):
    base = load("audit_interval", base_path).Interval
    factory = load("audit_candidate", candidate_path).make
    schedule = tuple(((0, (i*7) % 13 - 6),) for i in range(103))
    replay(base, factory, "ordinary", schedule, 12, ordinary())
    targets = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 8, 16, 3, 18, 11)
    table = tuple((v, i - 7) for i, v in enumerate(targets))
    ring = tuple(((i+1) % 19, 8-i) for i in range(19))
    replay(base, factory, "adversarial", (table,) * 17, 5, adversarial(table, ring))
    print("PASS. These checks do not exhaust larger state graphs or cache policies.")


if __name__ == "__main__":
    main(*argv[1:])
