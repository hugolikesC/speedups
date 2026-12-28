"""Audit ordered interval and repetition answers on a rotary print controller."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def reject(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = reject
    __bool__ = __repr__ = __iter__ = __getitem__ = __setattr__ = __delattr__ = reject


# Command tables. The wheel has 17 phases. Startup states 28 through 17
# descend to phase 1, so they enter an existing cycle away from phase 0.
ADVANCE = tuple(range(1, 17)) + (0, 1) + tuple(range(17, 28))
HOLD = tuple(range(29))
HOME = (0,) * 29
EMPTY = Opaque(())


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    readings = []
    for pos, item in enumerate(piece, offset):
        bias, links = item.value
        readings.append(bias + state - pos)
        state = links[state]
    peak = max(readings)
    rises = sum(a < b for a, b in zip(readings, readings[1:]))
    return state, Opaque((len(piece), sum(readings), readings[0], readings[-1],
                          rises, peak, readings.index(peak)))


def join(left, right):
    if not left.value:
        return right
    if not right.value:
        return left
    n, x, a, b, up, high, at = left.value
    m, y, c, d, more, other, when = right.value
    if other > high:
        high, at = other, n+when
    return Opaque((n+m, x+y, a, d, up+more+(b < c), high, at))


def literal(items, positions, state):
    # Independent one-reading-at-a-time oracle. No scan or join calls.
    count = total = climbs = 0
    for i in positions:
        adjustment, transition = items[i].value
        x = state - i + adjustment
        if not count:
            first = peak = x
            at = 0
        else:
            if x > last:
                climbs += 1
            if x > peak:
                peak, at = x, count
        last = x
        count += 1
        total += x
        state = transition[state]
    if not count:
        return state, ()
    return state, (count, total, first, last, climbs, peak, at)


def long_advance(items, i, count, state):
    # Closed form for this wheel only, with at least one full lap.
    bias, transition = items[i].value
    assert transition == ADVANCE and count >= 29
    base = bias - i
    lead = max(0, state-16)
    start = 1 if lead else state
    run = count-lead
    laps, tail = divmod(run, 17)
    total = count*base + lead*(state+17)//2 + 136*laps
    total += sum((start+j) % 17 for j in range(tail))
    rises = run-1 - (start+run-1)//17
    high, pos = (state, 0) if lead else (16, 16-state)
    return (start+run) % 17, (count, total, base+state, base+(start+run-1) % 17,
                              rises, base+high, pos)


def verify(reply, expected, context):
    if expected is None:
        if reply is not None:
            raise AssertionError((context, "mutator must return None"))
        return
    if (type(reply) is not tuple or len(reply) != 2 or
            type(reply[0]) is not int or type(reply[1]) is not Opaque):
        raise AssertionError((context, "incorrect reply types"))
    values = reply[1].value
    if type(values) is not tuple or any(type(v) is not int for v in values):
        raise AssertionError((context, "incorrect contribution types"))
    if (reply[0], values) != expected:
        raise AssertionError((context, "expected", expected, "got", (reply[0], values)))


class Replay:
    def __init__(self, modules, name, items, width, states):
        base, make = modules
        args = items, scan, join, EMPTY
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.name = name
        self.items = list(items)
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def do(self, op, *args):
        self.counts[op] += 1
        expected = None
        if op == "query":
            lo, hi, state = args
            expected = literal(self.items, range(lo, hi), state)
        elif op == "repeat":
            i, count, state = args
            if count > 256:
                expected = long_advance(self.items, i, count, state)
            else:
                expected = literal(self.items, (i,)*count, state)
        elif op == "replace":
            for i, item in args[0]:
                self.items[i] = item
        for name, engine in zip(("original", "candidate"), self.engines):
            context = self.name, sum(self.counts.values()), name, op
            reply = getattr(engine, op)(*args)
            verify(reply, expected, context)
            if expected is not None:
                self.saved.append((reply, expected, context))


def ordinary(modules):
    rng = Random(1)
    items = tuple(Opaque((rng.randrange(-50, 51), HOME if i % 19 == 18 else ADVANCE))
                  for i in range(73))
    test = Replay(modules, "ordinary", items, 4, 29)
    do = test.do
    do("query", 3, 70, 28)
    for t in range(20):
        i = rng.randrange(3, 70)
        do("repeat", i, rng.randrange(40), rng.randrange(29))
        token = Opaque((rng.randrange(-50, 51), HOLD if t % 3 else ADVANCE))
        do("replace", ((i, token),))
        do("query", 3, 70, 28)
        do("query", i, i+1, t)
        do("repeat", i, 11, t)
        if t == 10:
            do("clear")
    do("replace", ())
    do("query", 73, 73, 0)
    return test


def phase_changes(modules):
    atom = Opaque((-(1 << 63), ADVANCE))
    test = Replay(modules, "phase changes", (atom,)*56, 4, 29)
    do = test.do
    limit = 2**63-1
    for state in range(29):
        assert long_advance(test.items, 7, 43, state) == literal(test.items, (7,)*43, state)
    # Learn the lap first, then stop before reaching its anchor from a tail.
    do("repeat", 7, limit, 0)
    for length in (0, 1, 4, 5, 11, 14, 9, 27):
        do("repeat", 7, length, 28)
    for state in range(1, 12):
        do("repeat", 7, 16-state, state)
        do("repeat", 7, 17-state, state)
    for state in range(28, -1, -1):
        do("repeat", 7, limit-state, state)
    # One shared item at different absolute positions. Cross the learned-edge cap.
    for i in range(35):
        do("repeat", i, 45, 28)
    do("repeat", 7, limit, 0)
    replacement = Opaque((2**63-1, ADVANCE))
    do("replace", ((7, atom), (7, Opaque((0, HOME))), (7, replacement)))
    do("repeat", 7, limit, 0)
    do("repeat", 8, limit, 0)
    do("clear")
    do("repeat", 7, limit, 6)
    do("repeat", 7, 13, 7)
    # A late edit splits the right side first. An early edit then changes
    # its incoming state without touching the right side's stored items.
    do("query", 3, 56, 0)
    for i, action in ((55, HOLD), (42, HOLD), (3, HOLD), (42, HOME), (4, HOLD)):
        do("replace", ((i, Opaque((i, action))),))
        do("query", 3, 56, 0)
    do("query", 3, 51, 2)
    for positions in ((2, 51), (3, 7, 11), (3, 7, 11, 15)):
        do("replace", tuple((i, Opaque((-i, HOME))) for i in positions))
        do("query", 3, 51, 2)
    return test


def clipped_reads(modules):
    items = tuple(Opaque(((i % 7)*5, (0,))) for i in range(34))
    test = Replay(modules, "clipped reads", items, 9, 1)
    do = test.do
    do("query", 0, 34, 0)
    do("query", 1, 34, 0)
    for end in range(34, -1, -1):
        for begin in range(end+1):
            do("query", begin, end, 0)
    do("replace", ((33, Opaque((90, (0,)))),))
    for begin in (0, 1, 3, 8, 19, 2, 33):
        do("query", begin, 34, 0)
    do("repeat", 33, 0, 0)
    do("clear")
    do("query", 0, 34, 0)
    return test


def run(modules):
    tests = ordinary(modules), phase_changes(modules), clipped_reads(modules)
    saved = []
    total = 0
    for test in tests:
        test.do("query", 0, len(test.items), 0)
        saved.extend(test.saved)
        print(test.name, test.counts)
        total += sum(test.counts.values())
    print(total, "operations per evaluator")
    return saved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    original = load("original", argv[1])
    candidate = load("candidate", argv[2])
    retained = run((original.Interval, candidate.make))
    for record in retained:
        verify(*record)
    print("PASS", len(retained), "retained replies")
