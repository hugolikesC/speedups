"""Exact threshold queries by reward share. Run beside ranks.py with Python 3.10+."""
from collections import Counter
from fractions import Fraction
from itertools import groupby, product
from operator import itemgetter
from random import Random
from statistics import median
from sys import getsizeof
from time import perf_counter_ns

from ranks import Frontier, RankTable, Selection


def pooled(bins, rows):
    """Pool tied scores in one pass over a stable input, then scan occupied levels."""
    if type(bins) is not int:
        raise TypeError("bins must be a plain integer")
    if bins < 1:
        raise ValueError("need bins >= 1")
    sparse = type(rows) in (list, tuple) and bins >= 16 * len(rows)
    if sparse:
        counts = {}
        scale = len(rows) + 1  # Quotient counts negatives and remainder positives.
    else:
        yes, no = [0] * bins, [0] * bins
    for s, flag in rows:
        if type(s) is not int:
            raise TypeError("score must be a plain integer")
        if not 0 <= s < bins:
            raise ValueError("score outside the configured range")
        if type(flag) is not bool:
            raise TypeError("positive must be a bool")
        if sparse:
            counts[s] = counts.get(s, 0) + (1 if flag else scale)
        else:
            (yes if flag else no)[s] += 1

    blocks = []
    scores = sorted(counts, reverse=True) if sparse else range(bins - 1, -1, -1)
    for s in scores:
        x, y = divmod(counts[s], scale) if sparse else (no[s], yes[s])
        if x or y:
            while blocks:
                a, b, _ = blocks[-1]
                if a * x > b * y:
                    break
                blocks.pop()
                y += a
                x += b
            blocks.append((y, x, s))
    points = [Selection(bins, 0, 0)]
    pos = neg = 0
    for y, x, s in blocks:
        pos += y
        neg += x
        points.append(Selection(s, pos, neg))
    return tuple(points)


class ShareIndex:
    """Utility queries on a fixed tuple of Frontier vertices, including reject-all."""

    def __init__(self, vertices, size=None):
        if size is None:
            # Allow about 16 cells per vertex, rounded up and capped at 4096.
            size = min(4096, 1 << (16 * len(vertices) - 1).bit_length())
        if type(size) is not int or size < 1:
            raise ValueError("need a positive integer table size")
        self.vertices = vertices
        self.size = size
        self.edges = edges = []
        self.ranges = spans = {}
        table = []
        for i, (left, right) in enumerate(zip(vertices, vertices[1:])):
            x, y = right.negative - left.negative, right.positive - left.positive
            edges.append((x, y))
            cell, rem = divmod(size * x, x + y)
            # Include the edge at the first cell start on or past its breakpoint.
            table.extend([left] * (cell + bool(rem) - len(table)))
            if rem:
                spans.setdefault(cell, [i, i])[1] = i + 1
        table.extend([vertices[-1]] * (size + 1 - len(table)))
        for cell in spans:
            table[cell] = None
        self.table = tuple(table)

    def best_many(self, settings):
        size, table = self.size, self.table
        points, edges, spans = self.vertices, self.edges, self.ranges
        out = []
        for r, p in settings:
            if type(r) is not int or type(p) is not int:
                raise TypeError("reward and penalty must be plain integers")
            if r <= 0 or p < 0:
                raise ValueError("need reward >= 1 and penalty >= 0")
            cell = size * r // (r + p) if p else size
            winner = table[cell]
            if winner is None:
                lo, hi = spans[cell]
                while lo < hi:
                    mid = (lo + hi) // 2
                    x, y = edges[mid]
                    if r * y >= p * x:
                        lo = mid + 1
                    else:
                        hi = mid
                winner = points[lo]
            out.append(winner)
        return out


def direct(bins, rows, settings):
    """Check every threshold, preserving the highest cut in each empty gap."""
    cuts = [(bins, 0, 0)]
    a = b = 0
    for s, tied in groupby(sorted(rows, reverse=True), itemgetter(0)):
        for _, flag in tied:
            a += flag
            b += not flag
        cuts.append((s, a, b))
    out = []
    for r, p in settings:
        value, best = 0, cuts[0]
        for cut in cuts:
            gain = r * cut[1] - p * cut[2]
            if gain >= value:
                value, best = gain, cut
        out.append(best)
    return out


def single(bins, rows, r, p):
    """Checked rows, one known valid cost pair and a fixed list of observations."""
    scale = len(rows) + 1
    up, down = scale * r + 1, 1 - scale * p
    net = [0] * bins
    for s, flag in rows:
        if type(s) is not int or not 0 <= s < bins or type(flag) is not bool:
            raise ValueError("invalid row")
        net[s] += up if flag else down
    best = total = 0
    threshold = bins
    for s in reversed(range(bins)):
        total += net[s]
        if total > best:
            threshold, best = s, total
    gain, count = divmod(best, scale)
    pos = (gain + p * count) // (r + p)
    return Selection(threshold, pos, count - pos)


def compact(bins, rows, costs, tally=False):
    """Strong sparse baseline for a trusted nonempty list with in-range scores."""
    counts = Counter(rows) if tally else rows
    levels = sorted(set(map(itemgetter(0), counts)))
    rank = dict(zip(levels, range(len(levels))))
    if tally:
        table = RankTable(len(levels))
        table.adjust((rank[s], flag, n) for (s, flag), n in counts.items())
        hull = table.frontier()
    else:
        hull = Frontier.from_rows(len(levels), [(rank[s], f) for s, f in rows])
    levels.append(bins)
    jump = [None] * len(levels)
    for i, a, b in hull.vertices:
        jump[i] = Selection(levels[i], a, b)
    return [jump[w.threshold] for w in hull.best_many(costs)]


def sweep(index, sorted_costs):
    """Trusted inputs already sorted by increasing reward share."""
    i, edges, out = 0, index.edges, []
    for r, p in sorted_costs:
        while i < len(edges) and r * edges[i][1] >= p * edges[i][0]:
            i += 1
        out.append(index.vertices[i])
    return out


def small_checks():
    grid = list(product(range(1, 6), range(6)))
    for freq in product(range(3), repeat=6):
        rows = [(i // 2, bool(i % 2)) for i, n in enumerate(freq) for _ in range(n)]
        front = Frontier.from_rows(3, rows)
        points = pooled(3, iter(rows))
        expected = direct(3, rows, grid)
        assert points == front.vertices and front.best_many(grid) == expected
        assert [single(3, rows, r, p) for r, p in grid] == expected
        assert pooled(256, rows) == Frontier.from_rows(256, rows).vertices
        for size in (1, 3, 8):
            assert ShareIndex(points, size).best_many(iter(grid)) == expected


def compare(label, left, right, expected, order_rng, observe=lambda value: value):
    samples = [[], []]
    for fn in (left, right):
        assert observe(fn()) == expected
    first = [0, 0, 1, 1, order_rng.randrange(2)]
    order_rng.shuffle(first)
    for side in first:
        for i in (side, 1 - side):
            fn = (left, right)[i]
            start = perf_counter_ns()
            result = fn()
            samples[i].append(perf_counter_ns() - start)
            assert observe(result) == expected, label
            del result
    a, b = (median(values) / 1000 for values in samples)
    print(f"{label:26s} {a:9.2f} {b:9.2f} {a/b:6.2f}x")


def main():
    small_checks()
    rng, order = Random(1709), Random(3401)
    bins, rows = 1024, []
    for _ in range(16384):
        s = rng.randrange(bins)
        s -= s % 13 == 12  # Omit one score every thirteen levels.
        rows.append((s, rng.randrange(bins * bins) < s * s))
    costs = [(rng.randrange(1, 501), rng.randrange(501)) for _ in range(2048)]

    def old():
        return Frontier.from_rows(bins, rows)

    def new():
        return ShareIndex(pooled(bins, rows))

    front, index = old(), new()
    assert front.vertices == index.vertices
    k = 10**70
    close = [(k*x + d, k*y) for x, y in index.edges if x*y for d in (-1, 0, 1)]
    assert front.best_many(close) == index.best_many(close) == direct(bins, rows, close)
    expected = direct(bins, rows, costs)
    hits = sum(index.table[index.size * r // (r+p)] is not None for r, p in costs)
    print(f"{len(rows)} rows, {len(index.vertices)} vertices, {len(index.ranges)}/{index.size} split cells, "
          f"{hits}/{len(costs)} direct hits, {getsizeof(index.table, 0)} shallow table bytes")
    print(f"{len(close)} large-integer checks and 729 small histograms passed")
    delta = []
    for _ in range(5):
        start = perf_counter_ns()
        extra = ShareIndex(front.vertices)
        delta.append(perf_counter_ns() - start)
        assert extra.best_many(costs) == expected
        del extra
    print(f"Added setup on prepared vertices {median(delta)/1000:.2f} us")
    print("median wall time (us)      reference     share  ratio")
    compare("Frontier setup", old, new, expected, order, lambda obj: obj.best_many(costs))
    compare("Frontier build + batch", lambda: old().best_many(costs),
            lambda: new().best_many(costs), expected, order)
    compare("Frontier warm", lambda: front.best_many(costs),
            lambda: index.best_many(costs), expected, order)
    ranked = sorted(zip(costs, expected), key=lambda z: Fraction(z[0][0], sum(z[0])))
    ordered, gold = map(list, zip(*ranked))
    compare("trusted presorted sweep", lambda: sweep(index, ordered),
            lambda: index.best_many(ordered), gold, order)
    compare("one signed scan vs build", lambda: [single(bins, rows, *costs[0])],
            lambda: new().best_many(costs[:1]), expected[:1], order)

    small = Random(801)
    jobs = [([(small.randrange(8), small.choice((True, False))) for _ in range(8)], cost)
            for cost in costs[:64]]
    compare("64 independent 8-row jobs", lambda: [single(8, data, *cost) for data, cost in jobs],
            lambda: [ShareIndex(pooled(8, data)).best_many([cost])[0] for data, cost in jobs],
            [direct(8, data, [cost])[0] for data, cost in jobs], order)

    # A control with 32 different breakpoints strictly inside a single cell.
    sites = range(288, 256, -1)
    tied = [(s, f) for s in sites for f in [True] * (s-1) + [False] * s]
    tight = [(k*s + d, k*(s-1)) for k in range(1024, 1046) for s in sites for d in (-1, 0, 1)]
    rng.shuffle(tight)
    base, trial = Frontier.from_rows(1024, tied), ShareIndex(pooled(1024, tied))
    assert trial.ranges == {512: [0, 32]} and all(1024*r // (r+p) == 512 for r, p in tight)
    compare("Frontier warm, clustered", lambda: base.best_many(tight),
            lambda: trial.best_many(tight), direct(1024, tied, tight), order)

    # Compare both raw and compacted integer priorities, keeping original thresholds.
    wide, batch = 1 << 18, costs[:128]
    for domain in (range(wide), rng.sample(range(wide), 32)):
        sample = [(s := rng.choice(domain), rng.randrange(wide) < s) for _ in range(1024)]
        gold = direct(wide, sample, batch)
        print(f"1024 rows, {len(set(map(itemgetter(0), sample)))}/{wide} scores, 128 queries")

        def adaptive():
            return ShareIndex(pooled(wide, sample)).best_many(batch)

        if len(domain) == wide:
            compare("Frontier build + batch", lambda: Frontier.from_rows(wide, sample).best_many(batch),
                    adaptive, gold, order)
        compare("compact build + batch", lambda: compact(wide, sample, batch),
                adaptive, gold, order)
        if len(domain) == 32:
            compare("tally + compact + batch", lambda: compact(wide, sample, batch, tally=True),
                    adaptive, gold, order)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable correctness checks")
    main()
