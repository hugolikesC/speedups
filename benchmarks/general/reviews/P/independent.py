"""Compare report certificates with a periodic event index on exact job counts."""
from collections import Counter
from itertools import product
from random import Random

MODES = ("direct", "proof", "auto", "shared", "delta")


def direct(rows, x):
    return tuple((x + period - first) // period for period, first in rows)


def calendar(rows, work):
    """Compile phase ranks and original output positions, with a space guard."""
    n = len(rows)
    budget, groups = 8 * n, {}
    for i, (period, first) in enumerate(rows):
        group = groups.get(period)
        if group is None:
            budget -= period
            if budget < 0 or 4 * (len(groups) + 1) > n:
                work["discover"] += i + 1
                work["periods"] += len(groups) + 1
                work["decline"] += 1
                return None
            groups[period] = group = []
        group.append((first, i))
    work["discover"] += n
    work["periods"] += len(groups)
    table = []
    for period, group in groups.items():
        # Inclusive frequencies become exclusive ranks during counting sort.
        rank = [0] * period
        for first, _ in group:
            rank[first - 1] += 1
        for r in range(1, period):
            rank[r] += rank[r - 1]
        order = [None] * len(group)
        for first, i in group:
            rank[first - 1] -= 1
            order[rank[first - 1]] = i
        # Count per-cell writes, four record fields and one directory slot.
        work["build_writes"] += 2 * period - 1 + 4 * len(group) + 5
        table.append([period, rank, order, None])
    return table


class Board:
    """Fixed integer (period, first) pairs, 1 <= first <= period. Use a Counter."""

    def __init__(self, rows, mode, work):
        if mode not in MODES and mode != "uniform":
            raise ValueError("unknown method")
        self.rows, self.mode, self.work = rows, mode, work
        self.answer = self.x = self.root = self.limits = None
        self.broad = self.ready = False
        n = len(rows)
        if not n:
            self.mode = "direct"
            return
        if mode in ("shared", "delta"):
            self.table = calendar(rows, work)
            if self.table is None:
                self.mode = "direct"
            else:
                self.values = [None] * n
                work["build_writes"] += n
        if mode == "uniform":
            if any(p != n or f != i + 1 for i, (p, f) in enumerate(rows)):
                raise ValueError("uniform needs (n, 1), ..., (n, n) in that order")
            work["discover"] += n

    def _groups(self, x):
        w, values = self.work, self.values
        changed = 0
        for entry in self.table:
            period, rank, order, old = entry
            m = len(order)
            q, r = divmod(x, period)
            k = rank[r]
            total = q * m + k
            w["divmod"] += 1
            w["rank"] += 1
            if total == old:
                continue
            distance = m
            if self.mode == "delta" and old is not None:
                distance = abs(total - old)
                w["distances"] += 1
            if distance < m:
                # Walk the crossed IDs in [-m, m). Python's negative
                # indices wrap exactly once, in either direction.
                delta = 1 if total > old else -1
                start = k - distance if delta > 0 else k - m
                for j in range(start, start + distance):
                    values[order[j]] += delta
                changed += distance
                w["increments"] += distance
            else:
                # Large jumps can skip billions of releases in one pass.
                higher = q + 1
                for j in range(k):
                    values[order[j]] = higher
                for j in range(k, m):
                    values[order[j]] = q
                changed += m
            entry[3] = total
            w["cursor"] += 1
        w["rows"] += changed
        if changed:
            self.answer = tuple(values)
            w["slots"] += len(values)

    def _proof(self, x):
        # Exact specialization of reverse floor intervals: no trace needed.
        w, rows = self.work, self.rows
        n = len(rows)
        if self.root is None:
            self.values = [None] * n
            self.limits = [None] * n
            self.groups = [None] * ((n + 7) // 8)
            w["build_writes"] += 2 * n + len(self.groups)
            groups, dirty = range(len(self.groups)), range(n)
        else:
            w["tests"] += 1
            if self.root[0] <= x < self.root[1]:
                self.broad = False
                return
            groups, dirty = [], []
            for g, (low, high) in enumerate(self.groups):
                w["tests"] += 1
                if low <= x < high:
                    continue
                groups.append(g)
                for i in range(8 * g, min(n, 8 * g + 8)):
                    a, b = self.limits[i]
                    w["tests"] += 1
                    if not a <= x < b:
                        dirty.append(i)
            w["ids"] += len(dirty) + len(groups)
        broad = self.root is not None and 2 * len(dirty) > n
        retire = self.mode == "auto" and broad and self.broad
        self.broad = broad
        w["rows"] += len(dirty)
        for i in dirty:
            p, f = rows[i]
            if retire:
                self.values[i] = (x + p - f) // p
                w["floor"] += 1
            else:
                q, rem = divmod(x + p - f, p)
                self.values[i] = q
                self.limits[i] = (x - rem, x - rem + p)
                w["divmod"] += 1
                w["proofs"] += 1
        self.answer = tuple(self.values)
        w["slots"] += n
        if retire:
            self.mode = "direct"
            self.limits = self.groups = self.values = self.root = None
            w["retired"] += 1
            return
        for g in groups:
            self.groups[g] = _intersect(self.limits, 8 * g, min(n, 8 * g + 8), w)
        self.root = _intersect(self.groups, 0, len(self.groups), w)

    def read(self, x):
        """Return counts through integer tick x >= 0, in original job order."""
        n, w = len(self.rows), self.work
        w["calls"] += 1
        if self.x == x:
            w["hot"] += 1
            return self.answer
        if self.mode == "uniform":
            q, r = divmod(x, n)
            self.answer = (q + 1,) * r + (q,) * (n - r) if r else (q,) * n
            w["divmod"] += 1
            w["slots"] += n
            w["temp"] += n if r else 0
        elif self.mode in ("shared", "delta"):
            self._groups(x)
        elif self.mode == "proof" or (self.mode == "auto" and self.ready):
            self._proof(x)
        else:
            result = direct(self.rows, x)
            if self.mode == "auto" and self.answer is not None:
                w["pilot"] += n
                if 4 * sum(a == b for a, b in zip(result, self.answer)) >= 3 * n:
                    self.ready = True
                else:
                    self.mode = "direct"
            self.answer = result
            w["floor"] += n
            w["rows"] += n
            w["slots"] += n
        self.x = x
        return self.answer


def _intersect(pairs, start, stop, work):
    work["combined"] += stop - start
    work["nodes"] += 1
    lo, hi = pairs[start]
    for i in range(start + 1, stop):
        a, b = pairs[i]
        lo, hi = max(a, lo), min(b, hi)
    return lo, hi


def histories(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def job():
        period = (300, 600, 900)[pick(3)]
        return period, 1 + pick(period)

    n = 257
    jobs = tuple(tuple(job() for _ in range(n)) for _ in range(2))
    sparse = tuple(tuple((5000 + i, 1 + pick(5000 + i)) for i in range(n)) for _ in range(2))
    steady = []
    t = 500000
    for _ in range(96):
        t += 1 + pick(3)
        steady.append(t)
    scrub = [500000 + pick(180) for _ in steady]
    leaps = [500000 + 3200 * i + pick(300) for i in range(96)]
    yield "poll", jobs, steady
    yield "scrub", jobs, scrub
    yield "leap", jobs, leaps
    # Two large advances after a calm pilot, then local polling resumes.
    yield "burst", jobs, [x + 1800 * min(2, max(0, i - 2)) for i, x in enumerate(steady)]
    yield "sparse", sparse, steady
    yield "cold", jobs, steady[:1]
    # A round-robin allocator with one unit per tick across n lanes.
    yield "uniform", (tuple((n, i + 1) for i in range(n)),), list(range(n - 48, n + 48))


def replay(boards, stream, mode):
    work, machines, saved = Counter(), {}, []
    for t, ids in stream:
        page = []
        for j in ids:
            if j not in machines:
                machines[j] = Board(boards[j], mode, work)
            page.append(machines[j].read(t))
        saved.append(tuple(page))
    return tuple(saved), work


def changes(stream, answers):
    """Count differing cells directly from the immutable reference replies."""
    previous = {}
    writes = slots = 0
    for (_, ids), page in zip(stream, answers, strict=True):
        for j, row in zip(ids, page, strict=True):
            old = previous.get(j)
            if old != row:
                slots += len(row)
                writes += len(row) if old is None else sum(a != b for a, b in zip(old, row))
                previous[j] = row
    return writes, slots


def verify():
    # Enumerate all four-row phase assignments for periods 1..4 and all
    # ordered pairs of times up to two periods, including ties and rewinds.
    for p in range(1, 5):
        times = range(2 * p + 1)
        for fs in product(range(1, p + 1), repeat=4):
            board = Board(tuple((p, f) for f in fs), "delta", Counter())
            truth = [tuple(len(range(f, x + 1, p)) for f in fs) for x in times]
            for a, b in product(times, repeat=2):
                assert board.read(a) == truth[a] and board.read(b) == truth[b]
    boards = (((5, 2), (5, 2), (5, 4), (5, 4)), ((7, 7), (4, 2)), ())
    stream = [(0, ()), (2, (1, 0, 0)), (5, (0,)), (6, (2,)), (7, ()),
              (11, (1, 0)), (4, (0, 1, 2)), (2, (1,)), (1, (0, 0, 1))]
    expected = tuple(tuple(tuple(len(range(f, x + 1, p)) for p, f in boards[j])
                           for j in ids) for x, ids in stream)
    for mode in MODES:
        saved, _ = replay(boards, stream, mode)
        assert saved == expected
    mixed = tuple((p, 1 if i % 2 else p) for i in range(4) for p in (2, 3, 7))
    stream = [(x, (0,)) for x in (4, 5, 6, 10**30, 0, 1, 2, 6, 7, 8, 13, 0)]
    expected = tuple((tuple(0 if x < f else 1 + (x - f) // p for p, f in mixed),)
                     for x, _ in stream)
    for mode in MODES:
        saved, w = replay((mixed,), stream, mode)
        assert saved == expected
        if mode == "auto":
            assert w["retired"] == 1
        if mode == "delta":
            assert (w["rows"], w["slots"]) == changes(stream, expected)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify()
    fields = ("calls hot discover periods build_writes floor divmod rows increments "
              "tests proofs combined nodes ids pilot rank cursor distances slots temp "
              "decline retired").split()
    print("seed case mode", *fields)
    for seed in (15173, 80641):
        for label, jobs, times in histories(seed):
            stream = [(t, (0, 0) if len(jobs) == 1 else ((1, 0, 1, 0) if i % 2 else (0, 0, 1, 1)))
                      for i, t in enumerate(times)]
            expected = None
            for mode in MODES + (("uniform",) if label == "uniform" else ()):
                saved, w = replay(jobs, stream, mode)
                if expected is None:
                    expected = saved
                    needed = changes(stream, expected)
                assert saved == expected, (seed, label, mode)
                if mode == "proof" or (mode == "delta" and not w["decline"]):
                    assert (w["rows"], w["slots"]) == needed, (seed, label, mode)
                if mode == "auto" and label == "burst":
                    assert w["retired"] == len(jobs)
                print(seed, label, mode, *(w[key] for key in fields))


if __name__ == "__main__":
    main()
