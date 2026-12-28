"""Run with the reviewed interval.py and candidate.py paths, in that order."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Sealed:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "payload", value)

    def deny(self, *args):
        raise AssertionError("opaque value observed or changed")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __lt__ = __le__ = deny
    __gt__ = __ge__ = __iter__ = __getitem__ = __bool__ = __repr__ = deny


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    log = []
    total = 0
    for position, item in enumerate(piece, offset):
        routing, rate = item.payload
        dest = routing[state]
        if rate is not None:
            amount = rate + position + state - 3
            total += amount
            log.append((position, state, dest, amount))
        state = dest
    if not log:
        return state, None
    return state, Sealed((len(log), total, tuple(log[:8]), tuple(log[-8:])))


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, cost, head, tail = a.payload
    m, more, first, last = b.payload
    return Sealed((n + m, cost + more, (head + first)[:8], (tail + last)[-8:]))


def literal(data, positions, state):
    entries = []
    for pos in positions:
        routing, rate = data[pos].payload
        previous, state = state, routing[state]
        if rate is not None:
            entries.append((pos, previous, state, previous - 3 + pos + rate))
    if not entries:
        return state, None
    return state, (len(entries), sum(e[3] for e in entries),
                   tuple(entries[:8]), tuple(entries[-8:]))


# The first seven lanes rotate. The other lanes include a fork that joins
# an earlier path, a direct entry away from the anchor and two other cycles.
ROUTE = (1, 2, 3, 4, 5, 6, 0, 4, 7, 8, 8, 10, 2, 13, 15, 14, 14)


def long_expected(rule, pos, n, start):
    # Closed form only for this fixture. No route discovery or cached powers.
    routing, rate = rule.payload
    assert routing == ROUTE and start <= 12 and n > 32
    tails = ((), (), (), (), (), (), (), (7,), (8, 7), (9, 8, 7),
             (10, 8, 7), (11, 10, 8, 7), (12,))
    tail = tails[start]
    phase = start if start < 7 else (2 if start == 12 else 4)

    def lane(i):
        return tail[i] if i < len(tail) else (phase + i - len(tail)) % 7

    def entry(i):
        return pos, lane(i), lane(i + 1), rate + pos + lane(i) - 3

    if rate is None:
        return lane(n), None
    # The seven signed lane adjustments -3 through 3 sum to zero.
    rem = (n - len(tail)) % 7
    total = n * (rate + pos) + sum(i - 3 for i in tail)
    total += sum((phase + i) % 7 - 3 for i in range(rem))
    return lane(n), (n, total, tuple(entry(i) for i in range(8)),
                     tuple(entry(i) for i in range(n - 8, n)))


def typed(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(actual) is tuple:
        return len(actual) == len(expected) and all(typed(a, b) for a, b in zip(actual, expected))
    return actual == expected


def compare(actual, expected, context):
    if expected is None:
        assert actual is None, context
        return
    assert type(actual) is tuple and len(actual) == 2, context
    state, value = actual
    assert value is None or type(value) is Sealed, context
    decoded = state, value.payload if value is not None else None
    assert typed(decoded, expected), (context, expected, decoded)


class Replay:
    def __init__(self, base, make, items, width, states):
        self.data = list(items)
        args = items, scan, join, None
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def run(self, method, *args):
        self.counts[method] += 1
        want = None
        if method == "query":
            lo, hi, s = args
            want = literal(self.data, range(lo, hi), s)
        elif method == "repeat":
            pos, n, s = args
            if n > 32:
                want = long_expected(self.data[pos], pos, n, s)
            else:
                want = literal(self.data, (pos,) * n, s)
        elif method == "replace":
            for pos, item in args[0]:
                self.data[pos] = item
        for name, engine in zip(("base", "candidate"), self.engines):
            context = (name, method, self.counts[method])
            actual = getattr(engine, method)(*args)
            compare(actual, want, context)
            if want is not None:
                self.saved.append((actual, want, context))

    def finish(self, name):
        del self.engines
        for saved in self.saved:
            compare(*saved)
        print(name, self.counts, "retained replies", len(self.saved))


def ordinary(base, make):
    rng = Random(1)

    def station():
        return Sealed((tuple(rng.randrange(6) for _ in range(6)),
                       rng.choice((None, -5, -1, 4, 11))))

    items = tuple(station() for _ in range(47))
    job = Replay(base, make, items, 5, 6)
    for t in range(40):
        start = rng.randrange(6)
        pos = rng.randrange(47)
        job.run("query", 0, 47, start)
        job.run("repeat", pos, t % 27, start)
        if t % 3 == 0:
            job.run("replace", ((pos, station()), (46, station()), (pos, station())))
        job.run("query", pos // 2, 47 - t % 7, start)
        job.run("repeat", pos, t % 27, start)
        if t % 11 == 0:
            job.run("clear")
    job.run("replace", ())
    job.run("query", 47, 47, 5)
    job.finish("ordinary")


def adversarial(base, make):
    common = Sealed((ROUTE, -139))
    items = (common,) * 137
    job = Replay(base, make, items, 11, len(ROUTE))
    run = job.run
    # Discover from 9, anchoring at lane 4. Later 11 joins the known
    # tail at lane 8, while 12 enters the cycle at lane 2.
    for count in (0, 1, 16, 17, 18):
        run("repeat", 136, count, 9)
    for s in (11, 12, 0, 6, 3, 10, 9, 4):
        for n in (17, 2, 3, 4, 7, 29, (1 << 63) - 1):
            run("repeat", 136, n, s)
    for s in (13, 14, 15, 16):
        for n in (17, 18, 31, 32):
            run("repeat", 136, n, s)
    for laps in (15, 16, 17, 255, 256, 257, 4095, 4096, (1 << 60) - 1):
        for rest in (0, 1, 6):
            run("repeat", 136, 7 * laps + rest, 4)
    # Cross the repeated-answer cache limit, then revisit the oldest run.
    for i in range(514):
        run("repeat", 136, i + 33, i % 13)
    run("repeat", 136, 17, 9)
    for i in range(130):
        run("repeat", i, 1, 9)
    run("repeat", 136, (1 << 63) - 1, 9)

    for i in range(260):
        run("query", i % 19, 137 - i // 19, i % 17)
    quiet = Sealed((ROUTE, None))
    for replacement in (quiet, Sealed((ROUTE, 17)), common):
        run("query", 0, 137, 9)
        run("repeat", 136, 271, 11)
        run("replace", ((136, quiet), (0, common), (136, replacement)))
        run("query", 0, 137, 9)
        run("repeat", 136, 271, 11)
        run("repeat", 0, 271, 11)
    run("replace", tuple((i, quiet) for i in range(0, 137, 11)))
    run("query", 0, 137, 9)
    run("clear")
    run("query", 0, 137, 9)
    run("repeat", 0, (1 << 63) - 1, 12)
    job.finish("adversarial")


def stateless(base, make):
    quiet = Sealed(((0,), None))
    item = Sealed(((0,), 4))
    job = Replay(base, make, (quiet,) * 19, 3, 1)
    for change in (item, quiet):
        job.run("query", 0, 18, 0)
        job.run("query", 0, 19, 0)
        job.run("repeat", 18, 31, 0)
        job.run("replace", ((18, change),))
        job.run("query", 0, 19, 0)
        job.run("repeat", 18, 31, 0)
    job.run("clear")
    job.run("query", 0, 0, 0)
    job.finish("stateless")


def load(path, name):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    original = load(sys.argv[1], "original")
    target = load(sys.argv[2], "target")
    ordinary(original.Interval, target.make)
    adversarial(original.Interval, target.make)
    stateless(original.Interval, target.make)
