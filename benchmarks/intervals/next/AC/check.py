"""Run with the reviewed interval.py file as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Only the callbacks and the independent checker may open the box."""

    __slots__ = ("content",)

    def __init__(self, content):
        self.content = content

    def forbidden(self, *args):
        raise AssertionError("opaque value used as a key, condition or sequence")

    __eq__ = __lt__ = __hash__ = __bool__ = __iter__ = __getitem__ = forbidden


def transition(code, state, position):
    if code == 0:
        return state
    if code == 1:
        return (state + 1) % 13
    if code == 2:
        return state - 1 if state > 3 else (state + 1) % 4
    return (state * code + position) % 13


def scan(items, offset, state):
    assert type(items) is tuple and items
    trace = []
    for pos, item in enumerate(items, offset):
        x = item.content
        if x:
            trace.append((pos, x, state))
        state = transition(x, state, pos)
    return state, Box(tuple(trace)) if trace else None


def concatenate(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Box(a.content + b.content)


def expected(data, positions, state):
    trace = []
    for i in positions:
        x = data[i].content
        if x:
            trace.append((i, x, state))
        state = transition(x, state, i)
    return state, tuple(trace) if trace else None


def verify(reply, want):
    assert type(reply) is tuple and len(reply) == 2
    end, result = reply
    assert type(end) is int and end == want[0]
    if want[1] is None:
        assert result is None
    else:
        assert type(result) is Box and type(result.content) is tuple
        assert result.content == want[1]


def mixed(base):
    rng = Random(1)
    saved = []
    for n, width in ((0, 1), (1, 3), (37, 4), (68, 1), (74, 8), (25, 50)):
        data = [Box(i % 5) for i in range(n)]
        args = tuple(data), scan, concatenate, None
        engines = (base(*args, width=width, states=13),
                   make(base, *args, width=width, states=13))

        def check(mode, arg, end, state):
            positions = range(arg, end) if mode == "query" else (arg,) * end
            want = expected(data, positions, state)
            for engine in engines:
                reply = getattr(engine, mode)(arg, end, state)
                verify(reply, want)
                saved.append((reply, want))

        for s in range(3):
            check("query", 0, n, s)
        for pos in range(min(n, 5)):
            for s in (12, 9, 2, 0):
                for times in (0, 1, 4, 7, 13, 39, 20, 6, 83):
                    check("repeat", pos, times, s)
        for j in range(150):
            if j in (49, 120):
                for engine in engines:
                    assert engine.clear() is None
            if j % 9 == 0:
                edits = []
                if n:
                    pos = rng.randrange(n)
                    edits = [(pos, data[pos]), (pos, Box(0)), (pos, Box(2))]
                    if j % 45 == 0:
                        edits.extend((i, Box(rng.randrange(5))) for i in range(0, n, 2))
                for engine in engines:
                    assert engine.replace(tuple(edits)) is None
                for i, value in edits:
                    data[i] = value
                check("query", 0, n, j % 13)
                if n:
                    check("repeat", pos, 42, 12)
            lo = rng.randrange(n + 1)
            hi = rng.randrange(lo, n + 1)
            check("query", lo, hi, rng.randrange(13))
            if n and j % 3 == 0:
                check("repeat", rng.randrange(n), rng.randrange(65), rng.randrange(13))
        for engine in engines:
            assert engine.replace(()) is None
        del engines, engine
    for reply, want in saved:
        verify(reply, want)


def edited_ranges(base):
    # A non-None opaque identity, a clipped tail and arbitrary absolute offsets.
    def collect(piece, offset, state):
        assert type(piece) is tuple and piece
        return 0, Box(tuple((i, x.content) for i, x in enumerate(piece, offset)))

    rng = Random(2)
    data = [Box(i % 9) for i in range(131)]
    args = tuple(data), collect, concatenate, Box(())
    engines = (base(*args, width=5), make(base, *args, width=5))
    saved = []
    for step in range(20):
        edits = tuple((rng.randrange(131), Box(rng.randrange(17))) for _ in range(step % 4))
        for i, value in edits:
            data[i] = value
        for engine in engines:
            assert engine.replace(edits) is None
        for lo, hi in ((0, 131), (1, 131), (4, 130), (0, 0), (5, 15),
                       (rng.randrange(55), rng.randrange(63, 132))):
            want = 0, tuple((i, data[i].content) for i in range(lo, hi))
            for engine in engines:
                reply = engine.query(lo, hi)
                verify(reply, want)
                saved.append((reply, want))
        for engine in engines:
            verify(engine.repeat(37, 15), (0, ((37, data[37].content),) * 15))
    del engine, engines
    for reply, want in saved:
        verify(reply, want)


class Moments:
    """Ordered length, sum and sum weighted by zero-based position."""

    def __init__(self, period):
        self.period = period
        self.visits = self.scans = self.joins = 0

    def scan(self, items, offset, state):
        self.scans += 1
        self.visits += len(items)
        total = moment = 0
        for i in range(len(items)):
            total += state
            moment += state * i
            state = (state + 1) % self.period
        return state, (len(items), total, moment)

    def join(self, a, b):
        self.joins += 1
        return a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[0] * b[1]

    def oracle(self, state, n):
        m = self.period
        cycle = tuple((state + i) % m for i in range(m))
        q, r = divmod(n, m)
        total = q * sum(cycle) + sum(cycle[:r])
        weight = q * sum(i * x for i, x in enumerate(cycle))
        weight += m * (q * (q - 1) // 2) * sum(cycle)
        weight += sum((m * q + i) * cycle[i] for i in range(r))
        return (state + n) % m, (n, total, weight)


def counts(base):
    for name, factory in (("original", base), ("candidate", lambda *a, **k: make(base, *a, **k))):
        meter = Moments(97)
        index = factory((Box(1),), meter.scan, meter.join, (0, 0, 0), states=97)
        big = 2**63 - 1
        assert index.repeat(0, big, 51) == meter.oracle(51, big)
        print(name, "cold run", meter.scans, "scans", meter.joins, "joins")
        for s in range(97):
            for n in (1, 17, 96, 97, 98, big - s):
                assert index.repeat(0, n, s) == meter.oracle(s, n)

        meter = Moments(97)
        index = factory((Box(2),) * 257, meter.scan, meter.join, (0, 0, 0),
                        width=8, states=97)
        for s in range(12):
            assert index.query(0, 257, s) == meter.oracle(s, 257)
        print(name, "different starts", meter.visits, "visits", meter.scans,
              "scans", meter.joins, "joins")

        meter = Moments(97)

        def collapse(items, offset, state):
            meter.scans += 1
            meter.visits += len(items)
            return 0, (len(items), state, 0)

        index = factory((Box(1),) * 257, collapse, meter.join, (0, 0, 0),
                        width=8, states=97)
        for s in range(12):
            assert index.query(0, 257, s) == (0, (257, s, 0))
        print(name, "converging starts", meter.visits, "visits", meter.scans,
              "scans", meter.joins, "joins")


def main(path):
    spec = spec_from_file_location("original", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    mixed(module.Interval)
    edited_ranges(module.Interval)
    counts(module.Interval)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
