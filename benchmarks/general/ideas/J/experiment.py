"""Check a prior answer locally before recomputing it. Python 3.10+."""

from bisect import bisect_left, bisect_right
from heapq import heappop, heappush


def apply(rows, edits):
    for i, item in edits.items():
        rows[i] = item


def revise(rows, previous, edits, solve, valid, bound):
    """Commit a batch to owned records. The previous tuple must be current.

    For each edited index, valid checks the affected conditions on the old
    answer against the entire proposed batch. See idea.md for the contract.
    """
    if not edits:
        return previous
    n = len(rows)
    keep = 2 * len(edits) * bound(n) <= n
    if keep:
        for i, item in edits.items():
            # A negative index may alias another key in the same batch.
            if i < 0 or not valid(rows, previous, edits, i, item):
                keep = False
                break
    apply(rows, edits)
    return previous if keep else solve(rows)


# Dispatch queue. Equal priorities retain original job order.
def ranking(priorities):
    return tuple(sorted(range(len(priorities)), key=priorities.__getitem__))


def neighbors(rows, order, edits, i, priority):
    pos = bisect_left(order, (rows[i], i), key=lambda j: (rows[j], j))
    key = (priority, i)
    if pos:
        j = order[pos - 1]
        if (edits.get(j, rows[j]), j) > key:
            return False
    if pos + 1 < len(rows):
        j = order[pos + 1]
        if key > (edits.get(j, rows[j]), j):
            return False
    return True


# Greedy wrapping. Charge one space per word and allow a final virtual space.
WIDTH = 72


def wrapping(widths):
    ends, used = [], 0
    for i, width in enumerate(widths):
        if used + width + 1 > WIDTH + 1:
            ends.append(i)
            used = 0
        used += width + 1
    if widths:
        ends.append(len(widths))
    return tuple(ends)


def _maximal(rows, edits, start, end):
    used = 0
    for j in range(start, end):
        used += edits.get(j, rows[j]) + 1
    return (used <= WIDTH + 1 and
            (end == len(rows) or used + edits.get(end, rows[end]) + 1 > WIDTH + 1))


def lines(rows, ends, edits, i, width):
    line = bisect_right(ends, i)
    start = ends[line - 1] if line else 0
    if not _maximal(rows, edits, start, ends[line]):
        return False
    # A shorter first word might fit at the end of the previous line.
    if line and start == i:
        prior = ends[line - 2] if line > 1 else 0
        return _maximal(rows, edits, prior, start)
    return True


# Travel times to a depot at stop 0. Each stop has two local links and
# an express link. The direct solver runs Dijkstra on the reversed network.
OFFSETS = (-1, 1, -3)


def routes(times):
    n = len(times)
    dist = [None] * n
    dist[0] = 0
    heap = [(0, 0)]
    while heap:
        d, v = heappop(heap)
        if d != dist[v]:
            continue
        for mode, offset in enumerate(OFFSETS):
            u = (v - offset) % n
            candidate = d + times[u][mode]
            if dist[u] is None or candidate < dist[u]:
                dist[u] = candidate
                heappush(heap, (candidate, u))
    return tuple(dist)


def bellman(rows, dist, edits, i, travel):
    if i == 0:
        return True
    n = len(rows)
    left, right, express = i - 1, (i + 1) % n, (i - 3) % n
    a, b, c = travel
    x, y, z = a + dist[left], b + dist[right], c + dist[express]
    old = dist[i]
    if old != min(x, y, z):
        return False
    # Local equalities alone can be supported by a zero-cost cycle.
    # Require a tight step to a lower label or directly to the depot.
    return ((old == x and (a > 0 or left == 0)) or
            (old == y and (b > 0 or right == 0)) or
            (old == z and (c > 0 or express == 0)))


# The last function bounds data accesses for one check, including its edit.
RANK = (ranking, neighbors, lambda n: 2 * n.bit_length() + 8)
WRAP = (wrapping, lines, lambda n: n.bit_length() + 4 + 4 * ((WIDTH + 1) // 2 + 1))
TRIP = (routes, bellman, lambda n: 5)


def scenarios():
    n = 1024
    priorities = [32 * ((53 * i + 17) % n) for i in range(n)]
    widths = [7, 9, 6, 8] * (n // 4)
    minutes = [(4, 5 + i % 5, 16 + i % 7) for i in range(n)]
    for name, spec, rows, mild, adverse, dense in (
        ("rank", RANK, priorities, {i: priorities[i] + 1 for i in (8, 16)},
         -1, [v + 1 for v in priorities]),
        ("wrap", WRAP, widths, {i: widths[i] + 1 for i in (8, 16)},
         WIDTH, widths[1:] + widths[:1]),
        ("trip", TRIP, minutes, {i: (6, minutes[i][1], 12) for i in (8, 16)},
         (3, 5, 16), [(a, b, c + 1) for a, b, c in minutes]),
    ):
        reset = {i: rows[i] for i in mild}
        bad = {80: adverse}
        broken = {**mild, **bad}
        restored = {**reset, 80: rows[80]}
        yield name, spec, rows, (
            ("once", []),
            ("pair", [{8: mild[8]}]),
            ("mixed", [mild, bad, reset]),
            ("misses", [broken, restored, broken]),
            ("dense", [dict(enumerate(dense))]),
        )


class _Counted:
    """Test-only proxy counting logical accesses, with no clock."""

    def __init__(self, data, tally, name):
        self.data, self.tally, self.name = data, tally, name

    def __len__(self):
        return len(self.data)

    def __getitem__(self, i):
        result = self.data[i]
        self.tally[self.name] += 1
        return result

    def __setitem__(self, i, value):
        self.data[i] = value
        self.tally["writes"] += 1

    def items(self):
        for pair in self.data.items():
            self.tally["pairs"] += 1
            yield pair

    def get(self, i, default):
        self.tally["overlay"] += 1
        return self.data.get(i, default)


def measure(spec, initial, batches, reuse):
    from collections import Counter

    full, local, bound = spec
    t = Counter()
    rows = _Counted(initial.copy(), t, "rows")

    def solve(data):
        start = t["rows"]
        result = full(data)
        t["solves"] += 1
        t["fresh"] += t["rows"] - start
        t["slots"] += len(result)
        return result

    def valid(data, old, changes, i, item):
        t["checks"] += 1
        return local(data, _Counted(old, t, "prior"), changes, i, item)

    def probes():
        return (t["rows"] - t["fresh"] + t["prior"] + t["overlay"]
                + t["pairs"] - t["writes"])

    answers = [solve(rows)]
    for batch in batches:
        changes = _Counted(batch, t, "overlay")
        start, checks, solves = probes(), t["checks"], t["solves"]
        if reuse:
            result = revise(rows, answers[-1], changes, solve, valid, bound)
            assert probes() - start <= len(rows) // 2
            if t["solves"] == solves:
                t["hits"] += 1
            elif t["checks"] == checks:
                t["declined"] += 1
        else:
            apply(rows, changes)
            result = solve(rows)
        answers.append(result)
    assert t["pairs"] >= t["writes"] + t["checks"]
    t["guard"] = probes()
    return answers, t


def main():
    print("app  case   calls  solves  hits skip  direct  fresh  guard checks  slots D/R writes")
    for name, spec, initial, traces in scenarios():
        for label, batches in traces:
            expected, d = measure(spec, initial, batches, False)
            answers, r = measure(spec, initial, batches, True)
            assert answers == expected and d["writes"] == r["writes"]
            print(f"{name:4} {label:6} {len(answers):5} {r['solves']:7} "
                  f"{r['hits']:5} {r['declined']:4} {d['fresh']:7} {r['fresh']:6} "
                  f"{r['guard']:6} {r['checks']:6}  {d['slots']:4}/{r['slots']:<4} {r['writes']:6}")


if __name__ == "__main__":
    main()
