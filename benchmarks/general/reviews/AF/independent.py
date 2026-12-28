"""Exact first conflict in a calendar. Run with python3 -B independent.py."""

from bisect import bisect_right
from random import Random

LIMIT = 1 << 32


class Cost:
    def __init__(self):
        self.search = self.tests = self.wrapped = self.tighten = 0
        self.probes = self.guards = self.attempts = self.join_tests = 0
        self.writes = self.moves = self.holds = self.reads = self.joins = 0

    def guard(self, a, b):
        self.guards += 1
        return a < b

    def counts(self):
        return (self.search, self.tests, self.wrapped, self.tighten, self.probes,
                self.guards, self.attempts, self.join_tests, self.writes,
                self.joins, self.moves, self.holds, self.reads,
                self.tests + self.tighten + self.guards + self.join_tests)


class Axis:
    """Keep both bounds, or just the bound needed for a monotone corner."""

    __slots__ = ("v", "side", "cost", "lo", "hi")

    def __init__(self, value, side, cost):
        self.v, self.side, self.cost = value, side, cost
        self.lo, self.hi = 0, LIMIT

    def __lt__(self, cut):
        self.cost.wrapped += 1
        below = self.v < cut
        if below and self.side != "lower":
            self.cost.tighten += 1
            self.hi = min(self.hi, cut)
        if not below and self.side != "upper":
            self.cost.tighten += 1
            self.lo = max(self.lo, cut)
        return below


def trace_zero(decide, x, y, cost, full=False):
    """Default needs zero preserved by containment of nonempty intervals."""
    a = Axis(x, "both" if full else "lower", cost)
    d = Axis(y, "both" if full else "upper", cost)
    code = decide(a, d)
    if code:
        return code, None
    return 0, (a.lo, a.hi, d.lo, d.hi) if full else (a.lo, d.hi)


def combine(old, new, x, y, cost):
    """Reproduce the rectangle joins, counting endpoint comparisons."""
    l, r, b, t = old
    u, v, s, w = new
    cost.attempts += 1

    def eq(a, b):
        cost.join_tests += 1
        return a == b

    def inside(a, value, limit):
        cost.join_tests += 1
        if value < a:
            return False
        cost.join_tests += 1
        return value < limit

    # Both codes are necessarily zero, so omit the code comparison.
    if (eq(r, u) or eq(v, l)) and (eq(b, s) or eq(t, w)) and inside(b, y, t):
        cost.join_tests += 4
        return min(l, u), max(r, v), max(b, s), min(t, w)
    if (eq(t, s) or eq(w, b)) and (eq(l, u) or eq(r, v)) and inside(l, x, r):
        cost.join_tests += 4
        return max(l, u), min(r, v), min(b, s), max(t, w)
    return None


def prepare(blocks):
    """Input contract supplies chronologically sorted disjoint intervals."""
    depth = len(blocks).bit_length()
    assert len(blocks) == (1 << depth) - 1
    return (tuple(end for _, end in blocks),
            tuple(start + 1 for start, _ in blocks), depth)


class Lookup:
    def __init__(self, table, mode):
        self.table, self.mode = table, mode
        self.cost, self.cache = Cost(), []
        self.streak = self.pause = 0

    def search(self, x, y):
        ends, cuts, depth = self.table
        rank = bisect_right(ends, x)
        self.cost.search += 1
        # A perfect bisection tree takes exactly depth endpoint comparisons.
        self.cost.tests += depth + (rank < len(cuts))
        code = 0 if rank == len(cuts) or y < cuts[rank] else rank + 1
        return code, rank

    def promote(self, i):
        if i:
            self.cache.reverse()
            self.cost.moves += 1

    def decision(self, x, y):
        return self.search(x, y)[0]

    def __call__(self, x, y):
        c = self.cost
        if self.mode == "binary":
            return self.search(x, y)[0]
        if self.pause:
            self.pause -= 1
            c.holds += 1
            return self.search(x, y)[0]

        full = self.mode == "boxes"
        for i, box in enumerate(self.cache):
            c.probes += 1
            if full:
                l, r, b, t = box
                hit = (not c.guard(x, l) and c.guard(x, r)
                       and not c.guard(y, b) and c.guard(y, t))
            else:
                hit = not c.guard(x, box[0]) and c.guard(y, box[1])
            if hit:
                self.promote(i)
                self.streak = 0
                return 0

        self.streak += 1
        if self.streak == 8:
            self.streak, self.pause = 0, 32

        if self.mode == "gap":
            # Specialized rival knows the predecessor and successor semantics.
            code, i = self.search(x, y)
            if code:
                return code
            ends, cuts, _ = self.table
            c.reads += (i > 0) + (i < len(cuts))
            fresh = (ends[i-1] if i else 0, cuts[i] if i < len(cuts) else LIMIT)
        else:
            code, fresh = trace_zero(self.decision, x, y, c, full)
            if code:
                return code
            if full:
                for i, old in enumerate(self.cache):
                    merged = combine(old, fresh, x, y, c)
                    if merged is not None:
                        self.cache[i] = merged
                        c.writes += 1
                        c.joins += 1
                        self.promote(i)
                        return 0

        if len(self.cache) == 2:
            self.cache.pop()
        self.cache.insert(0, fresh)
        c.writes += 1
        return 0


def oracle(blocks, x, y):
    for i, (start, stop) in enumerate(blocks, 1):
        if start < y and x < stop:
            return i
    return 0


def samples(seed, family):
    rng = Random(seed)

    def pick(n):
        return int(n * rng.random())

    blocks = []
    end = 0
    for _ in range(255):
        start = end + 160 + pick(200)
        end = start + 5 + pick(80)
        blocks.append((start, end))

    rows = []
    step, offset = 2*pick(2048) + 1, pick(4096)
    for j in range(1024):
        if j % 128 == 0:
            anchors = [4 + 60*i + pick(50) for i in range(4)]
        if family == "pair":
            pos = anchors[j % 2]
        elif family == "adjacent":
            pos = anchors[0] + 1 - j % 2
        elif family == "rotate":
            pos = anchors[j % 4]
        else:
            if j % 16 == 0:
                pos = 1 + pick(253)
        k = (step*j + offset) % 4096
        x = blocks[pos-1][1] + k % 64
        y = blocks[pos][0] - k // 64
        if j % 64 == 31:
            y = blocks[pos][1] + 1 + pick(700)
        rows.append(((29*j + j//256) % 256, x, y))
    return blocks, rows


MODES = ("binary", "gap", "boxes", "corner")


def check():
    blocks = [(2, 4), (4, 6), (9, 11)]
    table = prepare(blocks)
    queries = [(x, y) for x in range(13) for y in range(x+1, 14)]
    expected = {q: oracle(blocks, *q) for q in queries}
    for mode in MODES:
        for first in queries:
            for second in queries:
                run = Lookup(table, mode)
                assert run(*first) == expected[first]
                assert run(*second) == expected[second]
        run = Lookup(table, mode)
        for q in queries + queries[::-1] + [(0, LIMIT-1), (LIMIT-2, LIMIT-1)]:
            assert run(*q) == oracle(blocks, *q)
            assert len(run.cache) <= 2


def replay(blocks, rows):
    table = prepare(blocks)
    assert len({key for key, _, _ in rows}) == 256
    assert all(0 <= x < y < LIMIT for _, x, y in rows)
    expected = [(key, oracle(blocks, x, y)) for key, x, y in rows]
    assert sum(bool(code) for _, code in expected) == 16
    for mode in MODES:
        run = Lookup(table, mode)
        saved = [(key, run(x, y)) for key, x, y in rows]
        counts = run.cost.counts()
        assert saved == expected
        assert len(run.cache) <= 2
        if mode in ("boxes", "corner"):
            assert run.cost.wrapped == run.cost.tests - 9*run.cost.holds
        if mode == "gap":
            gap_counts = counts
        if mode == "corner":
            assert counts[:2] + counts[4:6] == gap_counts[:2] + gap_counts[4:6]
        for key, x, y in reversed(rows[-32:]):
            assert run(x, y) == oracle(blocks, x, y)
        del run
        assert saved == expected
        yield counts


def main():
    check()
    print("family method searches tests wrapped tighten probes guards",
          "join_attempts join_tests writes joins promotions bypass extra_reads comparisons")
    for family in ("pair", "adjacent", "runs", "rotate"):
        results = [list(replay(*samples(seed, family))) for seed in (17, 83)]
        for mode, trials in zip(MODES, zip(*results)):
            print(family, mode, *(sum(col) for col in zip(*trials)))
    print("OK")


if __name__ == "__main__":
    main()
