"""Usage: python3 -B audit.py path/to/interval.py path/to/candidate.py"""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from random import Random
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def blocked(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = blocked
    __iter__ = __getitem__ = __bool__ = __repr__ = blocked
    __setattr__ = __delattr__ = blocked


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    assert type(offset) is type(state) is int
    total = weighted = 0
    records = []
    for i, item in enumerate(piece):
        dest, amount = item.value[state]
        records.append((offset + i, state, dest, amount, bool(amount)))
        state = dest
        total += amount
        weighted += (i + 1) * amount
    return state, Opaque((len(piece), total, weighted, tuple(records[:6]), tuple(records[-6:])))


def join(left, right):
    n, a, w, front, back = left.value
    m, b, v, first, last = right.value
    return Opaque((n + m, a + b, w + v + n * b, (front + first)[:6], (back + last)[-6:]))


def chronological(rows, indices, state):
    # The sum of cumulative amounts in reverse order gives each output
    # its one-based completion step as weight.
    log = []
    for pos in indices:
        nxt, units = rows[pos].value[state]
        log.append((pos, state, nxt, units, units != 0))
        state = nxt
    amounts = [record[3] for record in log]
    return state, (len(log), sum(amounts), sum(accumulate(reversed(amounts))),
                   tuple(log[:6]), tuple(log[-6:]))


def specified_walk(item, pos, count, state, tail, loop):
    # This oracle receives a known path from the test, without discovering
    # a route, composing contributions or calling the scanner.
    def at(i):
        if i < len(tail):
            return tail[i]
        return loop[(i - len(tail)) % len(loop)]

    def record(i):
        amount = item.value[at(i)][1]
        return pos, at(i), at(i + 1), amount, amount > 0

    assert at(0) == state
    total = moment = 0
    for i, q in enumerate(tail + loop):
        dest, units = item.value[q]
        assert dest == at(i + 1)
        if i >= count:
            continue
        visits = 1 if i < len(tail) else 1 + (count - i - 1) // len(loop)
        total += units * visits
        moment += units * (visits * (i + 1) + len(loop) * (visits * (visits - 1) // 2))
    first = tuple(record(i) for i in range(min(count, 6)))
    last = tuple(record(i) for i in range(max(0, count - 6), count))
    return at(count), (count, total, moment, first, last)


def exact(value, expected):
    assert type(value) is type(expected), (type(value), type(expected))
    if type(value) is tuple:
        assert len(value) == len(expected)
        for x, y in zip(value, expected):
            exact(x, y)
    else:
        assert value == expected, (value, expected)


def check_reply(reply, expected):
    if expected is None:
        assert reply is None
    else:
        assert type(reply) is tuple and len(reply) == 2 and type(reply[1]) is Opaque
        exact((reply[0], reply[1].value), expected)


class Audit:
    def __init__(self, base, candidate, rows, states, width):
        self.rows = list(rows)
        self.identity = Opaque((0, 0, 0, (), ()))
        args = rows, scan, join, self.identity
        self.engines = (base(*args, states=states, width=width),
                        candidate.make(base, *args, states=states, width=width))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def run(self, name, *args, path=None):
        if name == "query":
            lo, hi, q = args
            expected = chronological(self.rows, range(lo, hi), q)
        elif name == "repeat":
            pos, count, q = args
            if path is None:
                expected = chronological(self.rows, (pos,) * count, q)
            else:
                expected = specified_walk(self.rows[pos], pos, count, q, *path)
        else:
            expected = None
            if name == "replace":
                for i, item in args[0]:
                    self.rows[i] = item
        self.counts[name] += 1
        for kind, engine in zip(("base", "candidate"), self.engines):
            try:
                reply = getattr(engine, name)(*args)
                check_reply(reply, expected)
                if expected is not None:
                    if expected[1][0] == 0:
                        assert reply[1] is self.identity
                    self.saved.append((kind, reply, expected))
            except Exception:
                print("Failure", kind, "operation", sum(self.counts.values()), name)
                raise

    def finish(self, label):
        del self.engines
        for kind, reply, expected in self.saved:
            check_reply(reply, expected)
        print(label, self.counts, "saved replies verified", len(self.saved))


def ordinary(base, candidate):
    # Each batch adds units to the partially filled tray. Every eleven
    # units complete a tray. An edit changes the batch size at one slot.
    draw = Random(1).random

    def batch(n):
        return Opaque(tuple(((q + n) % 11, (q + n) // 11) for q in range(11)))

    rows = tuple(batch(1 + int(draw() * 31)) for _ in range(39))
    test = Audit(base, candidate, rows, 11, 5)
    run = test.run
    run("replace", ())
    run("query", 39, 39, 4)
    for day in range(16):
        i = int(draw() * 39)
        state = int(draw() * 11)
        run("query", 0, 39, state)
        run("query", max(0, i - 5), min(39, i + 9), state)
        run("repeat", i, day * 3, state)
        run("replace", ((i, batch(18)), (i, batch(2 + day)), (38, batch(16))))
        run("repeat", i, day * 3, state)
        run("query", 0, 39, state)
        run("query", 31, 39, state)
        if day in (5, 12):
            run("clear")
    test.finish("tray batches")


def adversarial(base, candidate, states):
    # Commands have multiple entry paths, two cycles and a fixed point.
    dest = (1, 2, 3, 4, 0, 6, 7, 4, 7, 10, 11, 9, 12, 8) + tuple(range(13, states - 1))

    def command(extra):
        return Opaque(tuple((v, q * q + 3 * q + extra) for q, v in enumerate(dest)))

    count = 131
    advance = Opaque(tuple(((q + 1) % states, q) for q in range(states)))
    test = Audit(base, candidate, (advance,) * count, states, 5)
    run = test.run
    for q in range(states):
        run("query", 0, count, q)
    pos = 14
    item = command(1)
    run("replace", ((pos, item), (130, item)))
    run("query", 0, count, states - 1)
    run("query", 1, count, 0)
    run("query", 124, count, 7)
    # Discover a rotated cycle at 3, stop just short of it from 4, then
    # enter via a new branch before the route from 4 has been completed.
    run("repeat", pos, states, 3)
    run("repeat", pos, 3, 4)
    run("repeat", pos, states + 1, 5)
    for q, distance in ((4, 4), (7, 5), (6, 6), (5, 7), (8, 6)):
        for n in (states, distance - 1, distance, distance + 1, states - 1):
            run("repeat", pos, n, q)

    cycle = (4, 0, 1, 2, 3)
    branch = tuple(range(states - 1, 12, -1)) + (8, 7)
    largest = (1 << 63) - 1
    for q, tail, loop in ((3, (), (3, 4, 0, 1, 2)), (5, (5, 6, 7), cycle),
                          (states - 1, branch, cycle), (10, (), (10, 11, 9)), (12, (), (12,))):
        for n in (largest, 1 << 60, largest - 1):
            run("repeat", pos, n, q, path=(tail, loop))

    # Exercise both exact-answer and lap eviction with many rotations.
    for i in range(136):
        run("repeat", pos, 80 + i, i % 5)
    run("repeat", pos, largest, 5, path=((5, 6, 7), cycle))
    run("repeat", 130, largest, 5, path=((5, 6, 7), cycle))
    run("replace", ((pos, item), (pos, advance), (pos, command(13))))
    run("repeat", pos, largest, 5, path=((5, 6, 7), cycle))
    run("repeat", 130, largest, 5, path=((5, 6, 7), cycle))
    run("query", 0, count, states - 1)
    run("clear")
    run("repeat", pos, largest, 5, path=((5, 6, 7), cycle))
    run("query", 0, count, states - 1)
    # Touch enough independent actions to reach both storage bounds.
    for i in range(count):
        run("repeat", i, 1, i % states)
    run("clear")
    for i in range(65):
        run("repeat", i, states, 0)
    run("repeat", 0, states, 0)
    test.finish("branched commands with %d states" % states)


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    if not __debug__ or len(argv) != 3:
        raise SystemExit(__doc__)
    base = load("original", argv[1]).Interval
    candidate = load("reviewed", argv[2])
    ordinary(base, candidate)
    for states in (64, 65):
        adversarial(base, candidate, states)
    print("PASS")
