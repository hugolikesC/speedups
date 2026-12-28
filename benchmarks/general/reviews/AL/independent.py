"""Exact stable minimax on fresh matrices. Run with python3 -B independent.py."""

from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass
class Work:
    cells: int = 0
    comparisons: int = 0       # Cell versus peak, cutoff, or score pair.
    probes: int = 0            # Subset of cells. First-column or promoted tests.
    slots: int = 0             # Cache slots initialized.
    lookups: int = 0
    writes: int = 0
    rejects: int = 0           # Within-request witness updates.
    balance: int = 0           # Meter updates including cooldown chunks.
    hints: int = 0             # Previous winner read/write pairs.


def peak(row, work):
    work.cells += len(row)
    work.comparisons += len(row) - 1
    return max(row)


def order(width, policy, i, table, latest, repeated, work):
    if policy == "cut":
        yield from range(width)
        return
    if policy == "latest":
        first, j = 0, latest
    else:
        # The guarded variant spends a cache lookup only after three tests.
        first = min(width, 3) if policy == "fourth" else 0
        yield from range(first)
        if first == width:
            return
        if repeated:
            j = latest
        else:
            work.lookups += 1
            j = table[i]
    if first < j < width:
        work.probes += 1
        yield j
        yield from range(first, j)
        yield from range(j + 1, width)
    else:
        yield from range(first, width)


class Selector:
    def __init__(self, policy):
        self.policy = policy
        self.last = 0
        self.credit = 8
        self.table = []

    def __call__(self, rows, work):
        n = len(rows)
        if not n:
            return None
        policy = self.policy
        if policy == "direct":
            work.comparisons += n - 1
            return min((peak(row, work), i) for i, row in enumerate(rows))

        work.hints += 1
        seed = self.last if self.last < n else 0
        best = peak(rows[seed], work), seed
        if policy in ("fourth", "eager") and len(self.table) != n:
            self.table = [-1] * n
            work.slots += n

        latest, repeated = -1, False
        for start, stop in ((0, seed), (seed + 1, n)):
            i = start
            while i < stop:
                if policy == "meter":
                    # The previous generic policy with a one-cell lower bound.
                    work.balance += 1
                    if self.credit < 0:
                        end = min(stop, i - self.credit)
                        self.credit += end - i
                        for j in range(i, end):
                            best = min(best, (peak(rows[j], work), j))
                            work.comparisons += 1
                        i = end
                        continue
                    work.cells += 1
                    work.probes += 1
                    work.comparisons += 1
                    if (rows[i][0], i) >= best:
                        self.credit = min(8, self.credit + 1)
                    else:
                        self.credit = self.credit - 1 if self.credit else -15
                        best = min(best, (peak(rows[i], work), i))
                        work.comparisons += 1
                else:
                    # Earlier indices must be allowed to win equal-score ties.
                    limit = best[0] + (i < best[1])
                    high = None
                    row = rows[i]
                    for j in order(len(row), policy, i, self.table, latest, repeated, work):
                        value = row[j]
                        work.cells += 1
                        work.comparisons += 1
                        if value >= limit:
                            if policy != "cut":
                                work.rejects += 1
                                repeated = j == latest
                                latest = j
                                if policy in ("fourth", "eager"):
                                    self.table[i] = j
                                    work.writes += 1
                            break
                        if high is None:
                            high = value
                        else:
                            work.comparisons += 1
                            high = max(high, value)
                    else:
                        best = high, i
                i += 1
        self.last = best[1]
        return best


POLICIES = ("direct", "meter", "cut", "latest", "fourth", "eager")


def snapshots(rng, family):
    n, width = 24, 64
    private = rng.sample(range(width), n)
    start = rng.randrange(n)
    for t in range(18):
        winner = (start + 5 * (t // 6)) % n if family == "local" else 0
        common = rng.randrange(width)
        rows = []
        for i in range(n):
            row = [rng.randrange(10, 100) for _ in range(width)]
            if i == winner:
                row[rng.randrange(width)] = 100
            else:
                if family == "local":
                    j = private[i] if rng.randrange(10) else rng.randrange(width)
                elif family == "common":
                    j = common
                else:
                    j = (3 if family == "stale" else 0) + (i + t) % 2
                row[j] = rng.randrange(130, 231)
            rows.append(row)
        yield rows


def verify(engines, rows, counts, saved):
    expected = min(((max(row), i) for i, row in enumerate(rows)), default=None)
    before = [w.cells for w in counts]
    for engine, work in zip(engines, counts):
        result = engine(rows, work)
        assert result == expected
        saved.append((result, expected))
    used = [w.cells - start for w, start in zip(counts, before)]
    assert 4 * used[4] <= 5 * used[2]
    assert used[5] <= 2 * used[2]


def check():
    rng = Random(407)
    engines = [Selector(p) for p in POLICIES]
    counts = [Work() for _ in POLICIES]
    saved = []
    for digits in product((-2, 3), repeat=10):
        verify(engines, [digits[:5], digits[5:]], counts, saved)
    for _ in range(500):
        width = rng.randrange(1, 19)
        rows = [[rng.randrange(-6, 7) for _ in range(width)] for _ in range(rng.randrange(15))]
        verify(engines, rows, counts, saved)
    del engines
    assert all(answer == expected for answer, expected in saved)


def demo():
    families = ("local", "common", "stale", "early")
    totals = {family: [Work() for _ in POLICIES] for family in families}
    saved = []
    for seed in (41, 73):
        rng = Random(seed)
        engines = [Selector(p) for p in POLICIES]
        for family in families:
            for rows in snapshots(rng, family):
                verify(engines, rows, totals[family], saved)
        del engines
    assert all(answer == expected for answer, expected in saved)
    print("family method", *vars(Work()))
    for family, counts in totals.items():
        for policy, work in zip(POLICIES, counts):
            print(family, policy, *vars(work).values())


if __name__ == "__main__":
    check()
    demo()
