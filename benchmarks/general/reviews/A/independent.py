"""Exact ordered inventory counts after batches of slot reassignments."""

from collections import Counter
from itertools import product
from random import Random


METHODS = ("direct", "guard", "live", "replay", "log", "surplus")


class Work:
    def __init__(self):
        self.builds = self.reads = self.moves = self.frozen = 0
        self.tests = self.steps = self.extra = self.peak = 0


def build(rows, bins, work):
    work.builds += 1
    counts = [0] * bins
    for label, _ in rows:
        counts[label] += 1
    return counts


def freeze(counts, work):
    work.frozen += 1
    return tuple(counts)


def rebuild(rows, edits, bins, saved, guard, work):
    """The original per-write proof accepts only unchanged categories."""
    pending = iter(edits)
    if guard and 8 * len(edits) <= len(rows):
        for i, new in pending:
            work.reads += 1
            old = rows[i][0]
            rows[i] = new
            if old != new[0]:
                break
        else:
            return saved
    for i, new in pending:
        rows[i] = new
    return freeze(build(rows, bins, work), work)


def maintain(rows, edits, counts, saved, method, work):
    """Maintain exact counts, with three choices for detecting cancellation."""
    moved = False
    compare_all = len(edits) >= len(counts)
    targets = [] if method == "log" and not compare_all else None
    work.reads += len(edits)
    for i, new in edits:
        a, b = rows[i][0], new[0]
        rows[i] = new
        if a != b:
            counts[a] -= 1
            counts[b] += 1
            work.moves += 1
            moved = True
            if targets is not None:
                targets.append(b)
    if not moved:
        return saved
    if method == "live":
        return freeze(counts, work)
    if compare_all:
        candidates = range(len(counts))
    elif targets is None:
        candidates = (new[0] for _, new in reversed(edits))
    else:
        work.extra += len(targets)
        work.peak = max(work.peak, len(targets))
        candidates = reversed(targets)
    # Any final surplus must be at the destination of at least one move.
    for b in candidates:
        work.tests += 1
        if counts[b] > saved[b]:
            return freeze(counts, work)
    return saved


def surplus(rows, edits, counts, saved, work):
    """Track positive excess over the previous answer in one pass."""
    remaining = len(edits)
    watching = 1 < remaining and 2 * remaining < len(counts)
    excess = 0
    moved = False
    work.reads += remaining
    for i, new in edits:
        remaining -= 1
        a, b = rows[i][0], new[0]
        rows[i] = new
        if a == b:
            continue
        x, y = counts[a], counts[b]
        if watching:
            # Use both pre-move counts. Losing one from a positive surplus
            # decreases excess. Adding one at or above the baseline raises it.
            excess += (y >= saved[b]) - (x > saved[a])
            work.tests += 2
            work.steps += 1
            if excess > remaining:
                watching = False
        counts[a], counts[b] = x - 1, y + 1
        work.moves += 1
        moved = True
    if not moved or (watching and excess == 0):
        return saved
    return freeze(counts, work)


def run(method, initial, edits, bins):
    rows = list(initial)
    work = Work()
    counts = build(rows, bins, work)
    saved = freeze(counts, work)
    if method in ("direct", "guard"):
        counts = None
    replies = [saved]
    for batch in edits:
        if counts is None:
            saved = rebuild(rows, batch, bins, saved, method == "guard", work)
        elif method == "surplus":
            saved = surplus(rows, batch, counts, saved, work)
        else:
            saved = maintain(rows, batch, counts, saved, method, work)
        replies.append(saved)
    return replies, rows, work


def oracle(initial, batches, bins):
    rows = list(initial)
    replies = []
    for edits in ((),) + batches:
        for i, new in edits:
            rows[i] = new
        counts = Counter(label for label, _ in rows)
        replies.append(tuple(counts[i] for i in range(bins)))
    return replies, rows


def compare(initial, batches, bins):
    expected, final = oracle(initial, batches, bins)
    distinct_runs = 1 + sum(x != y for x, y in zip(expected, expected[1:]))
    evidence = {}
    for method in METHODS:
        replies, rows, work = run(method, initial, batches, bins)
        # Check the complete sequence after discarding mutable count storage.
        assert replies == expected and rows == final, method
        assert all(type(r) is tuple and all(type(x) is int for x in r) for r in replies)
        if method in ("replay", "log") or (
                method == "surplus" and all(2 * len(batch) < bins for batch in batches)):
            assert work.frozen == distinct_runs, method
        evidence[method] = work
    return evidence


def cases():
    for name, seed, bins in (("keep", 61757, 1024), ("rotate", 71839, 1024),
                             ("mixed", 94117, 1024), ("drift", 109903, 1024),
                             ("late", 126271, 1024), ("buried", 163447, 1024),
                             ("tiny", 208697, 4)):
        rng = Random(seed)
        # The first stripe is a permutation. Remaining frequencies vary.
        labels = rng.sample(range(bins), bins)
        labels.extend(rng.randrange(bins) for _ in range(4096 - bins))
        initial = tuple((a, 0) for a in labels)
        batches = []
        if name == "drift":
            order = rng.sample(range(bins - 1), 96)
        for turn in range(3):
            if name == "drift":
                writes = [(i, labels[bins - 1]) for i in order[turn * 32:turn * 32 + 32]]
            elif name == "tiny":
                i, j = rng.sample(range(bins), 2)
                writes = [(i, labels[j]), (i, labels[i])] * 16
            else:
                ix = rng.sample(range(bins), 64)
                if name == "keep":
                    writes = [(i, labels[i]) for i in ix[:32]]
                elif name == "mixed":
                    writes = [(i, labels[i]) for i in ix]
                    writes[0], writes[-1] = (ix[0], labels[ix[-1]]), (ix[-1], labels[ix[0]])
                else:
                    length = {"rotate": 32, "late": 30, "buried": 31}[name]
                    ring = ix[:length]
                    writes = [(i, labels[j]) for i, j in zip(ring, ring[1:] + ring[:1])]
                    if name == "late":
                        writes += [(ix[30], labels[ix[31]]), (ix[30], labels[ix[32]])]
                    if name == "buried":
                        writes.insert(0, (ix[31], labels[ix[32]]))
            batches.append(tuple((i, (b, turn + 1)) for i, b in writes))
            for i, b in writes:
                labels[i] = b
            if name in ("late", "buried"):
                break
        yield name, seed, bins, initial, tuple(batches)


def exhaustive():
    # Pad to allow both admission rules to run on two-edit batches.
    count = 0
    actions = tuple(product(range(3), repeat=2))
    for seed_rows in product(range(3), repeat=3):
        initial = tuple((v, 0) for v in seed_rows) + ((4, 0),) * 13
        for pair in product(actions, repeat=2):
            changes = tuple((i, (b, k)) for k, (i, b) in enumerate(pair, 1))
            follow = ((0, (2, 3)),)
            compare(initial, (changes, (), follow), 8)
            count += 1
    print("PASS", count, "small scripts including empty batches and follow-up writes")


def boundaries():
    class Once:
        def __len__(self):
            return len(swap)

        def __iter__(self):
            assert not getattr(self, "used", False)
            self.used = True
            return iter(swap)

    rows = ((0, 0), (1, 0)) * 8
    swap = ((0, (1, 1)), (1, (0, 1)))
    first = compare(rows, (), 8)
    assert all(w.builds == w.frozen == 1 and w.reads == 0 for w in first.values())
    out, revised, work = run("surplus", rows, (Once(),), 8)
    assert out[0] is out[1] and work.steps == 2
    # A reply ordered by first occurrence would have changed in this swap.
    assert tuple(dict.fromkeys(x for x, _ in rows)) != tuple(dict.fromkeys(x for x, _ in revised))
    assert compare(rows, (swap,), 4)["surplus"].frozen == 2
    dense = tuple((i, (rows[i][0], 1)) for i in range(3))
    decline = compare(rows, (dense,), 8)["guard"]
    assert decline.reads == 0 and decline.builds == 2
    compare((), ((),), 2)
    print("PASS  one-pass input, order counterexample, both gates and cold start")


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    for name, seed, bins, initial, batches in cases():
        result = compare(initial, batches, bins)
        print(f"{name} seed={seed} rows={len(initial)} bins={bins}"
              f" calls={1 + len(batches)} writes={sum(map(len, batches))}")
        print("method     scans  zeroed  old  moves  tests  steps  logged  peak  copied")
        for method, w in result.items():
            print(f"{method:9} {w.builds * len(initial):6} {w.builds * bins:7}"
                  f" {w.reads:4} {w.moves:6}"
                  f" {w.tests:6} {w.steps:6} {w.extra:7} {w.peak:5} {w.frozen * bins:7}")
    print("PASS  all ordered replies and final slots match independent reconstruction")
    exhaustive()
    boundaries()


if __name__ == "__main__":
    main()
