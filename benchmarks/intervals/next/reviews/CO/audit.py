"""Typed packing-line audit. Pass interval.py and candidate.py, in that order."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "value", data)

    def deny(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = deny
    __iter__ = __bool__ = __repr__ = __setattr__ = __delattr__ = deny


def callbacks(capacity):
    def scan(piece, offset, fill):
        assert type(piece) is tuple and piece
        elapsed = boxes = times = 0
        first = last = None
        for i, order in enumerate(piece, offset):
            units, service = order.value
            elapsed += service + i
            combined = fill + units
            if combined < capacity:
                fill = combined
            else:
                full = combined == capacity
                last = (i, capacity if full else fill, full)
                if first is None:
                    first = last
                boxes += 1
                times += elapsed
                fill = 0 if full else units
        return fill, Opaque((elapsed, boxes, times, first, last))

    def join(left, right):
        a, n, x, first, last = left.value
        b, m, y, head, tail = right.value
        return Opaque((a + b, n + m, x + y + a * m,
                       first if n else head, tail if m else last))

    return scan, join, Opaque((0, 0, 0, None, None))


def replay(rows, capacity, op, a, b, fill=0):
    # Directly log every closure, then summarize that log independently.
    if op == "repeat" and b > 10000:
        # For this fixture, exact closure at step 7, then 15, 22, 29, ...
        units, service = rows[a]
        assert (capacity, units, fill) == (31, 4, 3)
        m = (b - 8) // 7
        ticks = a + service
        times = ticks * (7 + m * (30 + 7 * (m - 1)) // 2)
        return 4 * (1 + (b - 8) % 7), (ticks * b, m + 1, times,
                                       (a, 31, True), (a, 28, False))
    positions = range(a, b) if op == "query" else (a,) * b
    now = 0
    log = []
    for i in positions:
        size, cost = rows[i]
        now += cost + i
        if size > capacity - fill:
            log.append((now, (i, fill, False)))
            fill = 0
        fill += size
        if fill == capacity:
            log.append((now, (i, fill, True)))
            fill = 0
    return fill, (now, len(log), sum(t for t, _ in log),
                  log[0][1] if log else None, log[-1][1] if log else None)


def typed(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            typed(a, b) for a, b in zip(actual, expected))
    return actual == expected


def verify(result, expected, context):
    if expected is None:
        assert result is None, context
        return
    assert type(result) is tuple and len(result) == 2, context
    assert type(result[1]) is Opaque, context
    actual = result[0], result[1].value
    assert typed(actual, expected), (context, actual, expected)


class Audit:
    def __init__(self, engines, name, capacity, width, rows):
        base, make = engines
        self.name = name
        self.capacity = capacity
        self.source = tuple(rows)
        self.items = tuple(map(Opaque, self.source))
        self.rows = list(self.source)
        args = (self.items,) + callbacks(capacity)
        self.models = (base(*args, width=width, states=capacity),
                       make(base, *args, width=width, states=capacity))
        self.saved = []
        self.counts = Counter()

    def call(self, op, *args):
        self.counts[op] += 1
        expected = None
        inputs = args
        if op == "replace":
            edits, = args
            inputs = (tuple((i, Opaque(order)) for i, order in edits),)
            for i, order in edits:
                self.rows[i] = order
        elif op != "clear":
            expected = replay(self.rows, self.capacity, op, *args)
        for which, model in zip(("reference", "candidate"), self.models):
            context = (self.name, which, sum(self.counts.values()), op, args)
            result = getattr(model, op)(*inputs)
            verify(result, expected, context)
            if expected is not None:
                self.saved.append((result, expected, context))

    def finish(self):
        self.models = ()
        assert typed(tuple(x.value for x in self.items), self.source)
        for result, expected, context in self.saved:
            verify(result, expected, context)
        print(self.name, dict(self.counts))
        return self.counts


def ordinary(engines):
    rng = Random(1)

    def draw(n):
        return int(rng.random() * n)

    def order():
        return 1 + draw(10), 1 + draw(8)

    job = Audit(engines, "shift", 23, 7, tuple(order() for _ in range(93)))
    for turn in range(40):
        if turn in (12, 28):
            job.call("clear")
        if turn % 5:
            i = draw(93)
            job.call("replace", ((i, order()), (draw(93), order()), (i, order())))
        job.call("query", 4, 90, 9)
        job.call("repeat", draw(93), draw(70), draw(23))
        if turn % 4 == 0:
            start = draw(94)
            job.call("query", start, start + draw(94 - start), draw(23))
    return job.finish()


def repairs(engines):
    job = Audit(engines, "repairs", 31, 7, ((1, 2),) * 93)
    call = job.call
    # Offset 5, twelve whole blocks plus one item in the last block.
    call("query", 5, 90, 3)
    for i in (40, 5, 89, 39, 41, 4, 90, 12):
        call("replace", ((i, (2, 1)), (i, (4, 5))))
        call("query", 90, 90, 13)
        call("repeat", i, 0, 30)
        call("query", 5, 90, 3)
    for blocks in (9, 10, 1):
        call("replace", tuple((5 + j * 7, (j + 1, blocks)) for j in range(blocks)))
        call("query", 5, 90, 3)
    call("replace", ())
    call("query", 5, 90, 2)
    call("replace", ((40, (4, 8)),))
    call("clear")
    call("query", 5, 90, 3)

    # Learn a rotated cycle after shorter requests have left partial paths.
    for state, count in ((4, 2), (3, 6), (20, 10), (4, 3), (3, 7), (3, 0)):
        call("repeat", 40, count, state)
    for count in (14, 15, 16, 1 << 60, (1 << 63) - 1):
        call("repeat", 40, count, 3)
    call("replace", ((40, (4, 8)), (40, (5, 8))))
    call("repeat", 40, 16, 3)
    call("replace", ((40, (4, 9)),))
    call("repeat", 40, (1 << 63) - 1, 3)
    return job.finish()


def checkpoints(engines):
    job = Audit(engines, "checkpoints", 1, 3, ((1, 1),) * 1600)
    for d in (840, 900, 790):
        job.call("query", 1024 - d, 1037)
    for d in range(1, 530):
        job.call("query", 1024 - d, 1029 + d)
    for d in range(529, 0, -1):
        job.call("query", 1024 - d, 1031 + d)
    job.call("replace", ((1023, (1, 8)), (1024, (1, 9))))
    job.call("query", 1020, 1035)
    job.call("query", 1021, 1034)
    job.call("query", 1020, 1035)
    return job.finish()


def retirement(engines):
    job = Audit(engines, "partial paths", 128, 1, ((1, 2),))
    for q in range(100):
        job.call("repeat", 0, 96, q)
    job.call("repeat", 0, 96, 0)
    job.call("clear")
    job.call("repeat", 0, 129, 127)
    return job.finish()


def main(source, candidate):
    engines = load("baseline", source).Interval, load("subject", candidate).make
    total = Counter()
    for scenario in (ordinary, repairs, checkpoints, retirement):
        total.update(scenario(engines))
    print("PASS", sum(total.values()), "operations per engine", dict(total))


if __name__ == "__main__":
    if not __debug__ or len(argv) != 3:
        raise SystemExit("usage: python3 -B audit.py path/to/interval.py path/to/candidate.py")
    main(argv[1], argv[2])
