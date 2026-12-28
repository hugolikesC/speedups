"""Audit interval replies using print jobs and an independent completion ledger."""

from collections import Counter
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
        raise AssertionError("opaque object inspected, compared or changed")

    __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = __iter__ = reject
    __getattribute__ = __setattr__ = __delattr__ = reject


def fields(obj):
    return object.__getattribute__(obj, "fields")


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("scanner requires a nonempty tuple")
    count = elapsed = completion = peak = 0
    first = -1
    for pos, item in enumerate(piece, offset):
        pages, route = fields(item)
        if pages:
            cost = pages + state
            state = route[state]
            count += 1
            elapsed += cost
            completion += elapsed
            if cost > peak:
                peak, first = cost, pos
    if not count:
        return state, None
    return state, Opaque((count, elapsed, completion, peak, first))


def join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    n, t, area, peak, first = fields(left)
    m, u, extra, other, second = fields(right)
    if other > peak:
        peak, first = other, second
    return Opaque((n + m, t + u, area + extra + m * t, peak, first))


def ledger(jobs, positions, state):
    # Compute each contribution to the final sum by how many later jobs
    # it delays, independent of the scan and join implementations.
    costs = []
    for pos in positions:
        pages, route = jobs[pos]
        if pages:
            costs.append((pages + state, pos))
            state = route[state]
    if not costs:
        return state, None
    n = len(costs)
    elapsed = sum(t for t, _ in costs)
    area = sum((n - i) * t for i, (t, _) in enumerate(costs))
    peak, first = max(costs, key=lambda p: p[0])
    return state, (n, elapsed, area, peak, first)


def three_phase(pages, pos, count):
    # Known route 0 -> 1 -> 2 -> 0 from state zero, count at least three.
    elapsed = area = 0
    for phase in range(3):
        m = (count + 2 - phase) // 3
        elapsed += (pages + phase) * m
        area += (pages + phase) * (m * (count - phase) - 3 * m * (m - 1) // 2)
    return count % 3, (count, elapsed, area, pages + 2, pos)


def decoded(reply):
    if type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int:
        raise AssertionError("wrong pair or state type")
    state, obj = reply
    if obj is None:
        return state, None
    if type(obj) is not Opaque:
        raise AssertionError("wrong contribution type")
    value = fields(obj)
    if type(value) is not tuple or len(value) != 5 or any(type(x) is not int for x in value):
        raise AssertionError("wrong ledger field types")
    return state, value


class Audit:
    def __init__(self, api, name, jobs, width, states):
        base, make = api
        self.name = name
        self.jobs = list(jobs)
        data = tuple(map(Opaque, jobs))
        args = data, scan, join, None
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = Counter()
        self.number = 0

    def call(self, method, args, expected, detail=None):
        self.number += 1
        self.counts[method] += 1
        where = (self.name, self.number, method, detail if detail is not None else args)
        for source, engine in zip(("base", "candidate"), self.engines):
            try:
                reply = getattr(engine, method)(*args)
                if method in ("clear", "replace"):
                    if reply is not None:
                        raise AssertionError("mutator returned a value")
                    continue
                actual = decoded(reply)
                if actual != expected:
                    raise AssertionError(("expected", expected, "received", actual))
                self.saved.append((where, source, reply, expected))
            except Exception as exc:
                raise AssertionError((where, source)) from exc

    def query(self, lo, hi, state=0):
        expected = ledger(self.jobs, range(lo, hi), state)
        self.call("query", (lo, hi, state), expected)

    def repeat(self, pos, count, state=0):
        pages, route = self.jobs[pos]
        if count <= 128:
            expected = ledger(self.jobs, (pos,) * count, state)
        elif not pages:
            expected = state, None
        else:
            assert state == 0 and route[:3] == (1, 2, 0)
            expected = three_phase(pages, pos, count)
        self.call("repeat", (pos, count, state), expected)

    def edit(self, *changes):
        edits = tuple((pos, Opaque(job)) for pos, job in changes)
        self.call("replace", (edits,), None, changes)
        for pos, job in changes:
            self.jobs[pos] = job

    def clear(self):
        self.call("clear", (), None)

    def finish(self):
        del self.engines
        for where, source, reply, expected in self.saved:
            if decoded(reply) != expected:
                raise AssertionError(("saved reply changed", where, source))
        print(self.name, dict(self.counts), len(self.saved), "saved pairs checked")


def ordinary(api):
    rng = Random(1)

    def job():
        return rng.randrange(15), tuple(rng.randrange(8) for _ in range(8))

    queue = Audit(api, "print queue", tuple(job() for _ in range(97)), 5, 8)
    for i in range(72):
        lo = rng.randrange(50)
        hi = lo + rng.randrange(1, 40)
        mode = rng.randrange(8)
        queue.query(lo, hi, mode)
        queue.query(lo, hi + 5, mode)
        queue.repeat(lo, rng.randrange(50), mode)
        if i % 3 == 0:
            queue.edit((lo, job()), (hi, job()), (lo, job()))
            queue.query(lo, hi, mode)
            queue.repeat(lo, 12, mode)
        if i % 19 == 0:
            queue.clear()
    queue.finish()


def adversarial(api):
    route = (1, 2, 0, 4, 2, 3, 1, 6)
    single = Audit(api, "unaligned repairs", tuple((i % 11, (0,)) for i in range(257)), 3, 1)
    multi = Audit(api, "changing routes", tuple((1 + i % 13, route) for i in range(257)), 3, 8)
    for end in (192, 96, 48, 24):
        for inset in range(1, 6):
            single.query(inset, end - inset)
            multi.query(inset, end - inset, inset)
    # Exactly two widths, with complete blocks on only one side of the cut.
    for lo in (7, 10, 8, 11):
        single.query(lo, lo + 6)
        multi.query(lo, lo + 6, lo % 8)
    # Opposite sides of the cut at 96, and a change near the outer edge.
    for pos in (4, 95, 96, 47, 48, 189, 95):
        single.edit((pos, (22, (0,))), (pos, (0, (0,))))
        multi.edit((pos, (9, route[::-1])), (pos, (13, route)))
        for lo, hi in ((1, 190), (2, 188), (3, 94), (6, 46), (0, 21)):
            single.query(lo, hi)
            multi.query(lo, hi, pos % 8)

    # Sixty-one relative blocks. Positions 4 and 5 share a global block
    # but belong to separate leaves in the repair tree starting at 2.
    single.query(2, 183)
    for i in range(8):
        single.edit((4, (26 + i, (0,))), (5, (20 - i, (0,))))
        single.edit((182, (30 + i, (0,))), (183, (50, (0,))))
        single.query(2, 2)
        single.query(2, 183)
        single.repeat(182, i)
        single.query(2, 183)
    single.edit(*((i, (0, (0,))) for i in range(2, 183)))
    single.query(2, 183)
    single.edit((6, (4, (0,))))
    single.query(2, 183)
    single.edit((0, (50, (0,))))
    single.query(0, 183)
    single.edit((183, (11, (0,))))
    single.query(0, 257)

    # Reach a cycle at state 2 first. Enter again through every route.
    pos = 109
    multi.repeat(pos, 19, 3)
    for state in range(8):
        for count in (0, 1, 2, 3, 4, 5, 11, 41):
            multi.repeat(pos, count, state)
    for count in (129, 130, 131, 2**40 + 3, 2**63 - 1):
        multi.repeat(pos, count)
    for i in range(35):
        multi.repeat(i, i + 5, i % 8)
    multi.repeat(pos, 2**63 - 1)
    multi.edit((pos, (0, route)))
    multi.repeat(pos, 2**63 - 1)
    multi.edit((pos, (12, route)), (pos, (27, route)))
    multi.repeat(pos, 2**63 - 1)
    for queue in (single, multi):
        queue.edit()
        queue.clear()
        queue.query(0, 257)
        queue.query(257, 257)
        queue.repeat(1, 0)
        queue.finish()
    empty = Audit(api, "empty queue", (), 1, 8)
    empty.query(0, 0, 7)
    empty.edit()
    empty.clear()
    empty.query(0, 0, 0)
    empty.finish()


def main(original_path, candidate_path):
    original = load("original", original_path)
    candidate = load("candidate", candidate_path)
    api = original.Interval, candidate.make
    ordinary(api)
    adversarial(api)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
