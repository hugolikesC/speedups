"""Use two reviewed source paths, first interval.py and then candidate.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def deny(self, *args):
        raise AssertionError("attempt to inspect, compare or mutate opaque data")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = deny
    __bool__ = __repr__ = __setattr__ = __delattr__ = deny


def first_hold(piece, offset, state):
    assert type(piece) is tuple and piece
    for ticket in piece:
        if ticket.data > 0:
            return state, ticket
    return state, None


def earlier(a, b):
    return b if a is None else a


def holds(source, repeated, a, b, state):
    if repeated:
        section = source[a:a + 1] if b else ()
    else:
        section = source[a:b]
    return state, next((x for x in section if x > 0), None)


TRAYS = 300


def combine(a, b):
    if a is None or b is None:
        return b if a is None else a
    n, first, last, travel, drops = a.data
    m, start, end, length, falls = b.data
    return Opaque((n + m, first, end, travel + length,
                   drops + falls + (last[1] > start[1])))


def move(piece, offset, state):
    assert type(piece) is tuple and piece
    answer = None
    for index, item in enumerate(piece, offset):
        stride, wrap = item.data
        new = state + stride
        new = new % TRAYS if wrap else min(TRAYS - 1, max(0, new))
        distance = abs(stride) if wrap else abs(state - new)
        visit = index, new
        answer = combine(answer, Opaque((1, visit, visit, distance, 0)))
        state = new
    return state, answer


def carousel(source, repeated, a, b, state):
    if repeated:
        if b == 0:
            return state, None
        d, wrap = source[a]
        if wrap:
            first = (state + d) % TRAYS
            last = (state + d * b) % TRAYS
            wraps = (first + (b - 1) * d) // TRAYS
            drops = wraps if d >= 0 else b - 1 + wraps
            length = b * abs(d)
        else:
            first = max(0, min(state + d, TRAYS - 1))
            last = max(0, min(state + d * b, TRAYS - 1))
            drops = min(b - 1, (first - 1) // (-d) + 1) if d < 0 else 0
            length = abs(state - last)
        return last, (b, (a, first), (a, last), length, drops)

    if a == b:
        return state, None
    visits = []
    distance = 0
    for i in range(a, b):
        d, wrap = source[i]
        landing = state + d
        if wrap:
            distance += abs(d)
            landing %= TRAYS
        else:
            landing = sorted((0, landing, TRAYS - 1))[1]
            distance += abs(landing - state)
        visits.append(landing)
        state = landing
    drops = sum(x > y for x, y in zip(visits, visits[1:]))
    return state, (b - a, (a, visits[0]), (b - 1, visits[-1]), distance, drops)


def typed(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(typed(x, y) for x, y in zip(got, want))
    return got == want


def verify(got, want, where):
    if want is None:
        assert got is None, where
        return
    assert type(got) is tuple and len(got) == 2 and type(got[0]) is int, where
    part = got[1]
    assert part is None or type(part) is Opaque, where
    actual = got[0], None if part is None else part.data
    assert typed(actual, want), (where, "expected", want, "got", actual)


class Session:
    def __init__(self, factories, spec, records, width, states):
        base, make = factories
        scan, join, self.expect = spec
        self.source = list(records)
        self.items = tuple(Opaque(x) for x in records)
        args = self.items, scan, join, None
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, method, *args):
        self.counts[method] += 1
        passed = args
        if method == "replace":
            passed = (tuple((i, Opaque(x)) for i, x in args[0]),)
            for i, x in args[0]:
                self.source[i] = x
            want = None
        elif method == "clear":
            want = None
        else:
            a, b = args[:2]
            want = self.expect(self.source, method == "repeat", a, b,
                               args[2] if len(args) == 3 else 0)
        for name, engine in zip(("base", "candidate"), self.engines):
            where = name, sum(self.counts.values()), method, args
            got = getattr(engine, method)(*passed)
            verify(got, want, where)
            if want is not None:
                self.saved.append((got, want, where))

    def finish(self, name):
        self.engines = ()
        for got, want, where in self.saved:
            verify(got, want, where)
        print(name, self.counts, "retained replies", len(self.saved))


def ordinary(factories):
    # A newly held ticket can be hidden by a previous, unchanged winner.
    n = 267
    tickets = tuple(i + 1 if i in (0, 15, 34, 266) else 0 for i in range(n))
    spec = (first_hold, earlier, holds)
    session = Session(factories, spec, tickets, 8, 1)
    other = Session(factories, spec, tickets, 8, 1)
    call = session.call
    call("query", 0, n)
    call("query", 1, n)
    call("replace", ((13, 701), (266, 0), (265, 703)))
    call("query", 0, n)
    call("replace", ((13, 0), (13, 711), (265, 714)))
    call("query", 0, n)
    call("query", 1, 16)
    call("query", 256, n)
    other.call("query", 1, 16)
    call("replace", ((0, 0), (15, 0), (34, 0)))
    call("query", 2, n - 2)
    call("query", 0, n)
    call("replace", ())
    call("query", n, n)
    # End at the clipped final block and roll over the partial reply cache.
    for start in range(n):
        call("query", start, n)
    call("replace", ((265, 0), (266, 721)))
    call("query", n - 8, n)
    call("query", n - 7, n)
    # Fill enough distinct position caches to require eviction.
    for i in range(n):
        call("repeat", i, 11)
    for i in (0, 13, 265):
        call("repeat", i, 11)
    rng = Random(2)
    for j in range(100):
        i = rng.randrange(n)
        call("replace", ((i, j + 800), (i, 0 if j % 3 else j + 900)))
        call("query", 0 if j % 2 else rng.randrange(n), n)
        if j % 10 == 0:
            call("repeat", i, j)
    call("replace", tuple((i, 0) for i in range(0, n, 8)))
    call("query", 0, n)
    call("clear")
    call("query", 0, n)
    other.call("query", 0, n)
    session.finish("holds")
    other.finish("independent holds")
    empty = Session(factories, spec, (), 1, 1)
    empty.call("query", 0, 0)
    empty.call("replace", ())
    empty.call("clear")
    empty.call("query", 0, 0)
    empty.finish("empty")


def adversarial(factories):
    commands = ((1, False), (1, True), (4, True), (-5, True), (-3, False),
                (0, False), (9, True), (1, False), (-1, False))
    session = Session(factories, (move, combine, carousel), commands, 2, TRAYS)
    call = session.call
    limit = 2**63 - 1
    # A tail of 255 steps to a fixed point. Add one, then two predecessors.
    for start in (44, 43, 42, 44):
        call("repeat", 0, 513, start)
    call("query", 0, 9, 42)
    # One long cycle forces the binary fallback at a second position.
    for count in (0, 1, 8, 9, 256, 257, limit):
        call("repeat", 1, count, 299)
    for pos, period, adjacent in ((2, 75, 4), (3, 60, 295)):
        call("repeat", pos, period)
        for state in (adjacent, 0, 1):
            for count in (period - 2, period - 1, period, period + 1, limit, limit):
                call("repeat", pos, count, state)
    call("replace", ((1, (2, True)), (0, (-1, False)), (1, (-1, True))))
    call("repeat", 1, limit, 299)
    call("repeat", 0, 513, 42)
    call("query", 0, 9, 42)
    call("query", 1, 2, 299)
    call("clear")
    call("repeat", 1, limit, 299)
    call("query", 6, 6, 135)
    rng = Random(1)
    for turn in range(96):
        index = rng.randrange(len(commands))
        if turn % 7 == 0:
            call("replace", ((index, (rng.randrange(-12, 13), bool(turn % 2))),))
        state = rng.randrange(TRAYS)
        call("query", index, rng.randrange(index, len(commands) + 1), state)
        call("repeat", index, rng.choice((0, 1, 8, 9, 255, 256, 257, 1001)), state)
    session.finish("carousel")


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    factories = load("reference", sys.argv[1]).Interval, load("audited", sys.argv[2]).make
    ordinary(factories)
    adversarial(factories)
    print("PASS")
