"""Ordered replies to overlapping range requests on immutable indexed data."""

from dataclasses import dataclass


CAP = 16
MIN_SHARED = 32


@dataclass
class Work:
    lifts: int = 0
    joins: int = 0
    starts: int = 0
    rejected: int = 0
    tests: int = 0
    groups: int = 0
    grouped: int = 0
    comparisons: int = 0
    shifts: int = 0
    stitches: int = 0

    def overhead(self):
        # See idea.md for the operation model, including scratch traffic.
        return (self.starts + self.tests + self.groups + self.comparisons
                + self.shifts + 9 * self.grouped + 2 * self.stitches)


def _one(rows, lo, hi, lift, join, empty):
    if lo == hi:
        return empty
    value = lift(rows[lo])
    for i in range(lo + 1, hi):
        value = join(value, lift(rows[i]))
    return value


def direct(queue, lift, join, empty=None):
    for rows, lo, hi in queue:
        yield _one(rows, lo, hi, lift, join, empty)


def _order(queue, first, stop, side, work):
    # Right endpoints ascending, left endpoints descending. At most CAP indices.
    order = []
    for i in range(first, stop):
        endpoint = queue[i][side]
        pos = len(order)
        while pos:
            other = queue[order[pos - 1]][side]
            work.comparisons += 1
            if (other <= endpoint if side == 2 else other >= endpoint):
                break
            pos -= 1
        work.shifts += len(order) - pos
        order.insert(pos, i)
    return order


def _batch(queue, first, stop, pivot, lift, join, work):
    rows = queue[first][0]
    replies = [None] * (stop - first)
    # Everyone includes the pivot. Store the right part at each requested end.
    right = lift(rows[pivot])
    pos = pivot + 1
    for i in _order(queue, first, stop, 2, work):
        end = queue[i][2]
        for j in range(pos, end):
            right = join(right, lift(rows[j]))
        pos = end
        replies[i - first] = right

    # Prepend earlier records in original operand order. No inverse required.
    pos = pivot
    for i in _order(queue, first, stop, 1, work):
        start = queue[i][1]
        if start == pivot:
            continue
        if pos == pivot:
            left = lift(rows[pivot - 1])
            pos -= 1
        for j in range(pos - 1, start - 1, -1):
            left = join(lift(rows[j]), left)
        pos = start
        replies[i - first] = join(left, replies[i - first])
        work.stitches += 1
    return replies


def coalesce(queue, lift, join, empty=None, *, work=None):
    """Serve a finite, already queued sequence in order. See idea.md for assumptions."""
    if work is None:
        work = Work()
    first = 0
    while first < len(queue):
        rows, lo, hi = queue[first]
        work.starts += 1
        stop = first + 1
        pivot, fence = lo, hi
        if hi - lo >= MIN_SHARED:
            limit = min(len(queue), first + CAP)
            while stop < limit:
                source, a, b = queue[stop]
                work.tests += 1
                if source is not rows:
                    work.rejected += 1
                    break
                work.tests += 3
                p, q = max(pivot, a), min(fence, b)
                if q - p < MIN_SHARED:
                    work.rejected += 1
                    break
                pivot, fence = p, q
                stop += 1
        if stop == first + 1:
            yield _one(rows, lo, hi, lift, join, empty)
        else:
            work.groups += 1
            work.grouped += stop - first
            yield from _batch(queue, first, stop, pivot, lift, join, work)
        first = stop


def measure(method, queue, lift, join):
    """Count calls at the callback boundary, outside the two algorithms."""
    work = Work()

    def get(row):
        work.lifts += 1
        return lift(row)

    def combine(x, y):
        work.joins += 1
        return join(x, y)

    options = {} if method is direct else {"work": work}
    return list(method(queue, get, combine, **options)), work


def compare(queue, lift, join):
    expected, base = measure(direct, queue, lift, join)
    actual, used = measure(coalesce, queue, lift, join)
    assert actual == expected
    assert used.lifts <= base.lifts and used.joins <= base.joins
    singles = len(queue) - used.grouped
    assert (used.lifts + used.joins + used.overhead()
            <= base.lifts + base.joins + singles + 4 * used.rejected)
    return base, used


def applications():
    # Audio peak and energy, job completion times, monochrome layer compositing.
    audio = tuple((i * 73) % 1021 - 510 for i in range(1024))
    jobs = tuple((i % 13 + 1, i * 11 % 997) for i in range(1024))
    layers = tuple((i * 47 % 256, i * 31 % 256) for i in range(1024))
    yield (audio, lambda v: (abs(v), v * v),
           lambda a, b: (max(a[0], b[0]), a[1] + b[1]))
    yield (jobs, lambda v: (v[0], sum(v)),
           lambda a, b: (a[0] + b[0], max(a[1] + b[0], b[1])))
    yield (layers, lambda v: (v[0], v[0] & v[1]),
           lambda a, b: (a[0] | b[0], (a[1] & ~b[0]) | b[1]))


def queues(rows):
    sliding = [(rows, 2 * i, 512 + 2 * i) for i in range(16)]
    cold = [(rows, i, i + 48) for i in range(640, 1024, 48)]
    other = rows[::-1]
    separate = [(rows[i:j], 0, j - i) for _, i, j in cold]
    yield "sliding", sliding
    yield "switch", sliding[:11] + cold + sliding[12::-1]
    yield "versions", [(rows, 0, 512)] * 8 + separate + [(other, 0, 512)] * 8
    yield "disjoint", cold
    yield "alternating", [(s, 0, 512) for _ in range(8) for s in (rows, other)]
    yield "short", [(rows, 0, 31)] * 16
    yield "bridge", [(rows, 0, 32), (rows, 0, 1024), (rows, 32, 1024)]
    yield "threshold", [(rows, i, 62 - i) for i in range(16)]


def main():
    reference = {}
    for rows, lift, join in applications():
        results = {name: (len(q), *compare(q, lift, join)) for name, q in queues(rows)}
        if reference:
            assert results == reference
        reference = results
    print("Per application (three verified) | replies, direct lifts/joins, shared lifts/joins, overhead")
    print("Breakdown | starts, rejects, tests, groups, grouped, comparisons, shifts, stitches")
    for name, (n, d, c) in reference.items():
        print(name, n, d.lifts, d.joins, c.lifts, c.joins, c.overhead(), "|",
              c.starts, c.rejected, c.tests, c.groups, c.grouped, c.comparisons,
              c.shifts, c.stitches)


if __name__ == "__main__":
    main()
