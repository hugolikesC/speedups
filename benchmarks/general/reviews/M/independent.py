"""Exact change filtering for offset buckets. Optional comparison to a graph engine."""

from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import sys


class Crossings:
    """Return fresh differences only where the quotient might have changed.

    A difference emitted earlier can be stale. Its floor quotient remains
    valid until the next emission for that row. Only expose the quotient.
    """

    def __init__(self, values, period):
        if period <= 0:
            raise ValueError("period must be positive")
        self.width = period
        self.x = list(values)
        self.anchor = None
        self.bins = None

    def update(self, anchor, edits, stats=None):
        if stats is None:
            stats = Counter()
        n, w, old = len(self.x), self.width, self.anchor
        span = w if old is None else abs(anchor - old)
        dense = 2 * len(edits) >= n
        full = span >= w or (span > 0 and (dense or span + len(edits) >= n))
        if dense and self.bins is not None:
            stats["dropped_ids"] += n
            self.bins = None
        pairs = []
        if not full and span:
            if self.bins is None:
                self.bins = defaultdict(set)
                for i, x in enumerate(self.x):
                    self.bins[(x + 1) % w].add(i)
                stats["setup_ids"] += n
            stats["buckets"] += span
            groups = [self.bins.get(step % w, ())
                      for step in range(min(old, anchor) + 1, max(old, anchor) + 1)]
            candidates = sum(map(len, groups))
            full = candidates + len(edits) >= n
            if not full:
                stats["tested"] += candidates
                # The buckets are disjoint. Explicit replacements win.
                for ids in groups:
                    for i in ids:
                        if i not in edits:
                            pairs.append((i, self.x[i] - anchor))

        for i, x in edits.items():
            if self.bins is not None:
                stats["phase_checks"] += 1
                a, b = (self.x[i] + 1) % w, (x + 1) % w
                if a != b:
                    self.bins[a].remove(i)
                    if not self.bins[a]:
                        del self.bins[a]
                    self.bins[b].add(i)
                    stats["moves"] += 1
            self.x[i] = x
            if not full:
                pairs.append((i, x - anchor))
        if full:
            pairs = [(i, x - anchor) for i, x in enumerate(self.x)]
        self.anchor = anchor
        stats["edits"] += len(edits)
        stats["pairs"] += len(pairs)
        return pairs


# Simulated station concourse. Each pair gives walking time in half-minute
# units and the number of passengers in that group.
GROUPS = ((2, 7), (4, 13), (4, 11), (7, 12), (10, 30), (13, 5),
          (14, 8), (17, 10), (19, 7), (25, 2), (27, 4), (28, 3))
PERIOD, LIMIT = 30, 31


def slot(difference):
    return min(LIMIT, max(0, difference // PERIOD))


def count(q):
    return sum(size for walk, size in GROUPS if walk <= q)


def spare(q):
    return sum(size * max(0, q - walk) for walk, size in GROUPS)


def mean(people, total):
    return total // people if people else -1


def lookup():
    """Prefix recurrence for all possible displayed slots."""
    entering = [0] * (LIMIT + 1)
    for walk, size in GROUPS:
        entering[walk] += size
    people = total = 0
    answers = []
    for more in entering:
        total += people
        people += more
        answers.append((people, mean(people, total)))
    return answers


def scenario(seed, kind, n=96, rounds=120):
    rng = Random(seed)
    positions = list(range(n))
    rng.shuffle(positions)
    order = tuple(positions + [positions[0], positions[-1], positions[0]])
    start = [rng.randrange(1, LIMIT + 1) * PERIOD for _ in range(n)]
    if kind not in ("synchronized", "rebuild"):
        start = [x + rng.randrange(PERIOD) for x in start]
    anchor, frames = 0, [(0, {})]
    for t in range(1, rounds + 1):
        if kind == "synchronized":
            anchor, edits = t % 2, {}
        elif kind == "rebuild":
            if t % 2:
                anchor, edits = 1 - anchor, {}
            else:
                edits = {i: rng.randrange(1, LIMIT + 1) * PERIOD for i in range(n // 2)}
        elif kind == "dense":
            anchor += PERIOD
            edits = {i: anchor + rng.randrange(1, 970) for i in range(n)}
        else:
            anchor += {31: -5, 67: 30, 81: -2}.get(t, rng.choice((0, 1, 1, 1, 2, 3)))
            edits = {i: anchor + rng.randrange(1, 970)
                     for i in rng.sample(range(n), rng.randrange(4))}
        frames.append((anchor, edits))
    return start, frames, order


def reference(case):
    """Literal group totals rebuilt independently for every request."""
    start, frames, order = case
    x = start.copy()
    out = []
    for anchor, edits in frames:
        for i, value in edits.items():
            x[i] = value
        rows = []
        for eta in x:
            q = min(LIMIT, max(eta - anchor, 0) // PERIOD)
            people = total = 0
            for walk, size in GROUPS:
                if q >= walk:
                    people += size
                    total += size * (q - walk)
            rows.append((people, total // people if people else -1))
        out.append(tuple(v for i in order for v in rows[i]))
    return out


def table_run(case, indexed):
    start, frames, order = case
    answers = lookup()
    x, rows, out = None if indexed else start.copy(), [None] * len(start), []
    index = Crossings(start, PERIOD) if indexed else None
    stats, previous = Counter(), None
    for anchor, edits in frames:
        if index:
            for i, delta in index.update(anchor, edits, stats):
                rows[i] = answers[slot(delta)]
        else:
            for i, value in edits.items():
                x[i] = value
            active = range(len(x)) if previous != anchor else edits
            for i in active:
                rows[i] = answers[slot(x[i] - anchor)]
            stats["pairs"] += len(active)
            stats["edits"] += len(edits)
        previous = anchor
        out.append(tuple(v for i in order for v in rows[i]))
    stats["table_bins"] = len(answers)
    return out, stats


def graph_run(module, case, mode):
    """Optional use of the unmodified incremental runner supplied by the caller."""
    start, frames, order = case
    n = len(start)
    index = Crossings(start, PERIOD) if mode == "indexed" else None
    g = module.Graph(n if index else n + 1)
    subtract = g.register(lambda a, b: a - b)
    fuse = g.register(lambda a, b: slot(a - b))
    bucket, ready, wait, average = map(g.register, (slot, count, spare, mean))
    rows = []
    for i in range(n):
        if mode == "split":
            q = g.node(bucket, g.node(subtract, i, n))
        elif index:
            q = g.node(bucket, i)
        else:
            q = g.node(fuse, i, n)
        c = g.node(ready, q)
        rows.append((c, g.node(average, c, g.node(wait, q))))
    g.outputs = tuple(v for i in order for v in rows[i])
    engine = module.Pipeline(g, "regions", budget=192, audit=True)
    stats = Counter(steps=len(g.steps), operands=sum(len(a) for _, a in g.steps))
    replies = []
    for t, (anchor, edits) in enumerate(frames):
        if index:
            changes = index.update(anchor, edits, stats)
        else:
            changes = list(edits.items()) if t else list(enumerate(start))
            changes.append((n, anchor))
        replies.append(engine.update(changes))
        stats.update(engine.work)
        for node, _ in engine.trace:
            op = g.steps[node - g.sources][0]
            stats["slots"] += int(op in (fuse, bucket))
            if op in (ready, wait):
                stats["walk_tests"] += len(GROUPS)
            stats["reports"] += int(op == average)
    stats["peak"] = engine.cache.peak
    return replies, stats


def verify_crossings():
    totals = 0
    for width in range(1, 10):
        for old in range(-width, width + 1):
            for new in range(-width, width + 1):
                xs = list(range(-width - 1, width + 2))
                index = Crossings(xs, width)
                stats = Counter()
                saved = dict(index.update(old, {}, stats))
                for anchor, edits in ((new, {1: -new, 2: old}), (old, {}), (old, {0: 0})):
                    changes = index.update(anchor, edits, stats)
                    assert len(changes) == len(dict(changes))
                    saved.update(changes)
                    for i, x in edits.items():
                        xs[i] = x
                    assert all(saved[i] // width == (x - anchor) // width
                               for i, x in enumerate(xs))
                    if index.bins is not None:
                        assert sum(map(len, index.bins.values())) == len(xs)
                        assert all(i in index.bins[(x + 1) % width] for i, x in enumerate(xs))
                    totals += 1
    print("Signed quotient transitions passed", totals)


def main():
    if len(sys.argv) == 2:
        sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
        import experiment as original
    else:
        original = None
    verify_crossings()
    for kind in ("concourse", "synchronized", "dense", "rebuild"):
        sums = {"table": Counter(), "wheel": Counter()}
        if original:
            sums.update({k: Counter() for k in ("split", "fused", "indexed")})
        for seed in (6173, 9421, 17137):
            case = scenario(seed, kind)
            expected = reference(case)
            for mode in sums:
                if mode in ("table", "wheel"):
                    replies, stats = table_run(case, mode == "wheel")
                else:
                    replies, stats = graph_run(original, case, mode)
                # Compare every retained reply after all later changes.
                assert replies == expected and all(type(r) is tuple for r in replies)
                assert all(type(v) is int for r in replies for v in r)
                if "peak" in stats:
                    sums[mode]["peak"] = max(sums[mode]["peak"], stats.pop("peak"))
                sums[mode].update(stats)
        print(kind, "totals for three independent runs")
        for mode, stats in sums.items():
            print(mode, " ".join(f"{k}={stats[k]}" for k in sorted(stats)))


if __name__ == "__main__":
    main()
