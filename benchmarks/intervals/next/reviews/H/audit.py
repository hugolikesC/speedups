"""Check label roll accounting against literal printing and independent packing math."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Parcel:
    """Immutable wrapper for a job or a report. Only the application opens it."""
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("opaque object used as a key, condition or comparison")

    __setattr__ = __delattr__ = __bool__ = __eq__ = __lt__ = __repr__ = forbidden


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is Parcel:
        return same(a.fields, b.fields)
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def scanner(capacity):
    def scan(piece, offset, used):
        assert type(piece) is tuple and piece
        labels = full = scrap = 0
        first = last = None
        for i, job in enumerate(piece, offset):
            size, intact = job.fields
            if not size:
                continue
            if intact and used + size > capacity:
                scrap += capacity - used
                used = 0
            rolls, used = divmod(used + size, capacity)
            full += rolls
            labels += size
            last = (i, size, intact, used)
            if first is None:
                first = last
        return used, None if first is None else Parcel(labels, full, scrap, first, last)
    return scan


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    x, y = a.fields, b.fields
    return Parcel(x[0] + y[0], x[1] + y[1], x[2] + y[2], x[3], y[4])


def literal(jobs, positions, used, cap):
    """Print individual labels. Retain a ticket after each nonempty job."""
    tickets = []
    printed = finished = unused = 0
    for i in positions:
        size, intact = jobs[i].fields
        if intact and size > cap - used:
            unused += cap - used
            used = 0
        for _ in range(size):
            printed += 1
            used += 1
            if used == cap:
                finished += 1
                used = 0
        if size:
            tickets.append((i, size, intact, used))
    if not tickets:
        return used, None
    return used, Parcel(printed, finished, unused, tickets[0], tickets[-1])


def repeated(jobs, i, count, used, cap):
    """Count complete groups of equal jobs without expanding a long repetition."""
    size, intact = jobs[i].fields
    if not count or not size:
        return used, None
    first = size if intact and used + size > cap else used + size
    waste = 0
    if not intact or used + size * count <= cap:
        full, end = divmod(used + size * count, cap)
    else:
        fit = (cap - used) // size
        spare = cap - used - fit * size
        # Leave at least one job in the last group. Its roll stays open.
        per_roll = cap // size
        groups, extra = divmod(count - fit - 1, per_roll)
        waste = spare + groups * (cap - per_roll * size)
        final = (extra + 1) * size
        full = int(spare == 0) + groups * int(cap % size == 0) + int(final == cap)
        end = final % cap
    return end, Parcel(size * count, full, waste, (i, size, intact, first % cap),
                       (i, size, intact, end))


class Session:
    def __init__(self, base, make, data, cap, width, counts):
        self.jobs, self.cap, self.counts = list(data), cap, counts
        args = tuple(data), scanner(cap), join, None
        opts = dict(width=width, states=cap)
        self.engines = (base(*args, **opts), make(base, *args, **opts))
        self.saved = []

    def call(self, op, *args):
        self.counts[op] += 1
        expected = None
        if op == "query":
            lo, hi, start = args
            expected = literal(self.jobs, range(lo, hi), start, self.cap)
        elif op == "repeat":
            i, count, start = args
            expected = repeated(self.jobs, i, count, start, self.cap)
            if count <= 128:
                assert same(expected, literal(self.jobs, [i] * count, start, self.cap))
        elif op == "replace":
            for i, job in args[0]:
                self.jobs[i] = job
        for tag, engine in zip(("original", "candidate"), self.engines):
            answer = getattr(engine, op)(*args)
            if not same(answer, expected):
                raise AssertionError((tag, op, self.counts[op], "wrong value, order or type"))
            if expected is not None:
                self.saved.append((tag, answer, expected))

    def verify(self):
        for tag, answer, expected in self.saved:
            if not same(answer, expected):
                raise AssertionError((tag, "saved answer changed"))


def ordinary(base, make, counts):
    rng = Random(1)
    data = tuple(Parcel(rng.randrange(1, 49), bool(rng.randrange(2))) for _ in range(113))
    test = Session(base, make, data, 256, 9, counts)
    call = test.call
    for turn in range(32):
        lo = rng.randrange(113)
        state = rng.randrange(256)
        call("query", lo, rng.randrange(lo, 114), state)
        call("repeat", lo, rng.randrange(45), state)
        if turn % 3 == 0:
            call("replace", ((lo, Parcel(0, False)), (lo, Parcel(turn + 2, True))))
        call("query", 0, 113, state)
        if turn in (8, 21):
            call("clear")
    test.verify()


def adversarial(base, make, counts):
    # Uneven page boundaries, a heavily reused interior cut, and blank pages.
    n = 1031
    data = tuple(Parcel(int(i % 127 == 17), False) for i in range(n))
    test = Session(base, make, data, 1, 96, counts)
    call = test.call
    for j in range(40):
        call("query", 1 + 13*j % 113, n - 1 - 17*j % 97, 0)
    for i in range(516):
        call("query", i, i + 1, 0)
    call("query", 0, n, 0)
    cuts = [i * n // 32 for i in range(33)]
    for i in cuts[1:-1:3]:
        call("repeat", i, 17, 0)
        call("replace", ((i, Parcel(0, False)), (i - 1, Parcel(1, True))))
        call("query", i - 1, i + 1, 0)
        call("replace", ((i, Parcel(1, True)), (i, Parcel(2, False))))
        call("repeat", i, 17, 0)
        if i % 2:
            call("query", 17, n - 19, 0)
        call("query", 0, n, 0)
    call("replace", tuple((i, Parcel(i % 3, False)) for i in cuts[:-1]))
    call("clear")
    call("query", 0, n, 0)
    call("query", 9, n - 7, 0)
    call("repeat", n - 1, 31, 0)
    call("replace", ((n - 1, Parcel(3, False)),))
    call("repeat", n - 1, 31, 0)
    call("query", 0, n, 0)
    call("replace", ())
    test.verify()

    # Single-page whole replies are cached separately. Edit to and from a blank.
    test = Session(base, make, (Parcel(0, False),) * 3, 1, 128, counts)
    call = test.call
    for size in (2, 0, 1):
        call("query", 0, 3, 0)
        call("replace", ((1, Parcel(size, False)),))
        call("query", 0, 3, 0)
        call("query", 1, 2, 0)
        call("repeat", 1, 2**63 - 1, 0)
        call("clear")
    test.verify()

    # Incoming state labels on either side of a byte boundary. Keeping seven
    # labels together creates a transient before a repeated packing pattern.
    for cap in (255, 256):
        jobs = tuple(Parcel(i % 19 + 1, True) for i in range(39))
        test = Session(base, make, jobs, cap, 3, counts)
        call = test.call
        for start in (cap - 1, 0, 1, 73, cap - 2, 16):
            call("query", 0, len(jobs), start)
            call("query", 2, 38, start)
            for count in (0, 1, 15, 16, 17, 35, 36, 37, 72, 2**63 - 1):
                call("repeat", 6, count, start)
        call("replace", ((6, Parcel(7, True)), (6, Parcel(85 if cap == 255 else 64, False))))
        call("query", 0, len(jobs), 0)
        call("repeat", 6, 2**63 - 1, 73)
        call("clear")
        call("repeat", 6, 2**63 - 1, 73)
        call("query", len(jobs), len(jobs), cap - 1)
        test.verify()


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("reviewed_interval", original).Interval
    make = load("reviewed_candidate", candidate).make
    for scenario in (ordinary, adversarial):
        counts = Counter()
        scenario(base, make, counts)
        print("PASS", scenario.__name__, sum(counts.values()), "requests per engine", dict(counts))


if __name__ == "__main__":
    main(*sys.argv[1:])
