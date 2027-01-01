"""Differential checks for ordered work on a programmable parts feeder."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def reject(self, *args):
        raise AssertionError("operation on opaque data")

    __setattr__ = __delattr__ = __repr__ = __bool__ = reject
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = reject


def callbacks(preview):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is type(state) is int
        events = []
        total = moment = 0
        for pos, part in enumerate(piece, offset):
            units, active, turns = part.fields
            if active:
                move = (state + 1)*units + pos % 11 - 5
                events.append((pos, state, move, move < 0))
                total += move
                moment += len(events)*move
            state = turns[state]
        if not events:
            return state, None
        fields = tuple(events[:3]) if preview else (len(events), total, moment, events[0], events[-1])
        return state, Opaque(fields)

    def join(left, right):
        if left is None:
            return right
        if right is None:
            return left
        if preview:
            if len(left.fields) == 3:
                return left
            return Opaque((left.fields + right.fields)[:3])
        n, x, u, first, _ = left.fields
        m, y, v, _, last = right.fields
        return Opaque((n+m, x+y, u+v+n*y, first, last))

    return scan, join


def oracle(live, op, args, preview):
    # Evaluate plain records without using the tested scan, join or index.
    start, count, state = args
    long_run = op == "repeat" and count > 24 and not preview
    if op == "query":
        positions = range(start, count)
    else:
        positions = (start,) * min(count, 3 if preview else 24)
    modes = [state]
    events = []
    for pos in positions:
        units, active, turns = live[pos]
        if active:
            move = units + units*state - 5 + pos % 11
            events.append((pos, state, move, move < 0))
        state = turns[state]
        modes.append(state)
    if long_run:
        # Every generated transition has settled to a period dividing twelve.
        # Sum the arithmetic progression of visit numbers for each residue.
        assert modes[12] == modes[24]
        turns, tail = divmod(count-12, 12)
        state = modes[12+tail]
        if not events:
            return state, None
        assert len(events) == 24
        total = moment = 0
        for j, event in enumerate(events):
            times = 1 if j < 12 else turns + (j-12 < tail)
            total += times * event[2]
            moment += (times*(j+1) + 6*times*(times-1)) * event[2]
        return state, (count, total, moment, events[0], events[12+(count-13) % 12])
    if not events:
        return state, None
    if preview:
        return state, tuple(events[:3])
    total = sum(e[2] for e in events)
    moment = sum(i*e[2] for i, e in enumerate(events, 1))
    return state, (len(events), total, moment, events[0], events[-1])


def same(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    return x == y


def verify(reply, expected, where):
    if expected is None:
        assert reply is None, where
        return
    assert type(reply) is tuple and len(reply) == 2, where
    state, value = reply
    assert value is None or type(value) is Opaque, where
    actual = state, None if value is None else value.fields
    assert same(actual, expected), (where, expected, actual)


def exercise(base, make, name, items, width, states, requests):
    preview = states == 1
    scan, join = callbacks(preview)
    live = [x.fields for x in items]
    inputs = list(zip(items, live))
    engines = (base(items, scan, join, None, width=width, states=states),
               make(base, items, scan, join, None, width=width, states=states))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, (op, *args) in enumerate(requests, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, part in args[0]:
                live[i] = part.fields
                inputs.append((part, part.fields))
        elif op != "clear":
            expected = oracle(live, op, (*args, 0) if len(args) == 2 else args, preview)
        for role, engine in zip(("original", "candidate"), engines):
            where = (name, number, op, role)
            try:
                reply = getattr(engine, op)(*args)
            except Exception as error:
                raise AssertionError(where) from error
            verify(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    for reply, expected, where in saved:
        verify(reply, expected, where + ("saved",))
    assert all(same(part.fields, raw) for part, raw in inputs)
    print(name, *(f"{key}={value}" for key, value in counts.items()),
          f"calls={sum(counts.values())}", f"saved_per_engine={len(saved)//2}")


def ordinary():
    rng = Random(1)
    rotate = tuple((i+1) % 12 for i in range(12))
    branch = (1, 2, 3, 0, 1, 4, 5, 6, 2, 8, 9, 10)
    n = 347
    items = tuple(Opaque((rng.randrange(-30, 31), i % 7 != 6, rotate)) for i in range(n))
    ops = [("query", 0, n, s) for s in range(12)]
    # One tour per position exceeds 4096 distinct one-step transitions.
    ops.extend(("repeat", i, 12, 0) for i in range(n))
    ops.extend(("repeat", 0, k, k % 12) for k in range(13, 704))
    ops.extend([("repeat", 0, 12, 0), ("query", 0, n, 3), ("replace", ())])

    # Starting at 7 makes mode 1 the first recurring mode. From 11 the route
    # meets the old path at mode 2 after four visits, still three from mode 1.
    p = n - 2
    fresh = Opaque((-18, True, branch))
    ops.append(("replace", ((p, items[p]), (p, fresh), (p, fresh))))
    for s in (7, 11, 2, 0, 1):
        for k in (5, 8, 4, 6, 7, 11, 12, 13, 0, 1, 2**63-1):
            ops.append(("repeat", p, k, s))
    ops.extend([("query", 0, n, 3), ("query", 1, n, 3),
                ("replace", ((p, items[0]), (p, fresh), (p, items[p]))),
                ("repeat", p, 2**63-1, 11), ("query", 1, n, 3)])
    for k in range(24):
        a, b = sorted((rng.randrange(n+1), rng.randrange(n+1)))
        s, i = rng.randrange(12), rng.randrange(n)
        ask = ("query", a, b, s)
        run = ("repeat", i, 10**12+k, s)
        change = Opaque((k-10, k % 3 != 0, branch))
        ops.extend([ask, run, ("replace", ((i, items[0]), (i, change))), run, ask])
        if k in (8, 19):
            ops.extend([("clear",), run, ask, ("query", b, b, s)])
    return items, 13, 12, ops


def adversarial():
    def station(i, active):
        return Opaque((i, active, (0,)))

    # Seventeen pages, with the final page clipped to one position.
    items = tuple(station(i, i < 5 or i in (8, 19, 20, 32, 60, 64)) for i in range(65))
    whole = ("query", 0, 65)
    edge = ("query", 55, 65)
    pulse = ("repeat", 64, 2**63-1)
    ops = [whole, edge, pulse]
    ops.extend(("query", i % 13, i % 13 + 8 + i//13) for i in range(520))
    # A saturated left prefix hides edits on its right. Reveal them later
    # without editing the hidden positions again.
    edits = tuple((p, station(100+j, True)) for j, p in enumerate((64, 4, 60, 5, 8, 4)))
    ops.extend([("replace", edits), whole, pulse, edge, ("query", 4, 64)])
    for page in (0, 1, 2, 4, 5, 8, 15):
        off = tuple((p, station(p, False)) for p in range(page*4, page*4+4))
        ops.extend([("replace", off), whole, edge])
    # Eight dirty pages remain sparse. A ninth forces a dense reset.
    ops.extend([("replace", tuple((4*i, station(-i, True)) for i in range(8))),
                ("query", 0, 7), ("replace", ((32, station(-20, True)),)),
                whole, ("query", 0, 64), ("query", 1, 65), edge,
                ("replace", ((64, station(0, False)),)), pulse, whole,
                ("clear",), edge, whole, ("query", 65, 65), ("repeat", 0, 0)])
    return items, 4, 1, ops


def main():
    if len(sys.argv) != 3 or not __debug__:
        raise SystemExit("python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY")
    base = load("original_interval", sys.argv[1]).Interval
    make = load("checked_candidate", sys.argv[2]).make
    exercise(base, make, "ordinary", *ordinary())
    exercise(base, make, "adversarial", *adversarial())
    print("PASS immediate and saved answers matched the independent oracle")


if __name__ == "__main__":
    main()
