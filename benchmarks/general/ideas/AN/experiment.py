"""Bounded memoization for pure operations on immutable byte chunks."""

from collections import Counter
from functools import lru_cache


class ChunkMemo:
    """One instance per pure function and fixed context. See idea.md."""

    def __init__(self, fn, meter=None):
        self.fn = fn
        self.meter = meter
        self.trial = [None] * 8
        self.kept = [None] * 8
        self.debt = [0] * 4
        self.misses = self.skip = 0

    def __call__(self, x):
        n = len(x)
        if n < 64 or n > 1023:
            return self.fn(x)

        # Never bank credit. Pay down a failed check even on skipped requests.
        b = n.bit_length() - 7
        if self.debt[b]:
            self.debt[b] = max(0, self.debt[b] - n)
        if self.skip:
            self.skip -= 1
            return self.fn(x)

        a, mid, z = x[0], x[n // 2], x[-1]
        tag = (n << 24) | (a << 16) | (mid << 8) | z
        i = (n + 3 * a + 5 * mid + 7 * z) & 7
        p, h = self.trial[i], self.kept[i]
        m = self.meter
        if m is not None:
            m["probes"] += 1

        # Identity is conclusive. A tag match merely nominates a candidate.
        match = None
        if p is not None and p[1] is x:
            match = p
        elif h is not None and h[1] is x:
            match = h
        else:
            candidate = p if p is not None and p[0] == tag else h
            if candidate is not None and candidate[0] == tag:
                if self.debt[b]:
                    if m is not None:
                        m["blocked"] += 1
                elif candidate[1] == x:
                    match = candidate
                    if m is not None:
                        m["equal"] += 1
                        m["equal_bytes"] += n
                else:
                    self.debt[b] = 8 * n
                    if m is not None:
                        m["failed"] += 1
                        m["failed_bytes"] += n

        if match is not None:
            self.misses = 0
            if m is not None:
                m["hits"] += 1
            if match is p:
                self.kept[i], self.trial[i] = p, h
                if m is not None:
                    m["promotions"] += 1
            # Don't let a same-tag rival shadow the confirmed key next time.
            other = self.trial[i]
            if other is not None and other[0] == tag:
                self.trial[i] = None
                if m is not None:
                    m["drops"] += 1
            return match[2]

        result = self.fn(x)
        self.trial[i] = (tag, x, result)
        if m is not None:
            m["admissions"] += 1
            m["replaced"] += p is not None
        self.misses = min(3, self.misses + 1)
        if self.misses == 3:
            self.skip = 7
        return result


def smooth(row):
    """Three-tap image filter, interior pixels only."""
    return bytes((row[j - 1] + 2 * row[j] + row[j + 1] + 2) // 4
                 for j in range(1, len(row) - 1))


def separators(record):
    """Offsets of CSV commas outside double-quoted fields."""
    result = []
    quoted = False
    for j, c in enumerate(record):
        if c == 34:
            quoted = not quoted
        elif c == 44 and not quoted:
            result.append(j)
    return tuple(result)


def earnings(rewards):
    """Maximum earnings from jobs on nonconsecutive days."""
    two_back = best = 0
    for pay in rewards:
        two_back, best = best, max(best, two_back + pay)
    return best


def image(i):
    return bytes((i + j // 8 + (j * j // 32)) % 256 for j in range(256))


def csv(i):
    return (b'%d,"blue, green",%d,"small ""box""",' % (i, 3 * i)) * 6 + b'end'


def jobs(i):
    return bytes((i + 7 * j + (j % 7) ** 2) % 251 for j in range(180))


def phases(build):
    shared = [build(i) for i in range(3)]
    yield "repeat", [shared[i % 3] if i % 2 else build(i % 3) for i in range(72)]
    yield "unrelated", [build(i) for i in range(10, 106)]
    yield "return", [build(i % 3) for i in range(72)]
    yield "new-run", [build(120) for _ in range(48)]


def counted(fn, counts, label):
    def call(x):
        counts[label] += 1
        counts[label + "_bytes"] += len(x)
        return fn(x)
    return call


def compare(fn, stream):
    """Each method consumes the same prebuilt inputs in the same order."""
    counts = Counter()
    direct = counted(fn, counts, "direct")
    memo = ChunkMemo(counted(fn, counts, "memo"), counts)
    lru = lru_cache(maxsize=16)(counted(fn, counts, "lru"))
    for name, inputs in stream:
        before = counts.copy()
        expected = list(map(direct, inputs))
        actual = list(map(memo, inputs))
        assert actual == expected
        lru_outputs = list(map(lru, inputs))
        assert lru_outputs == expected
        stats = counts - before
        assert stats["direct"] == stats["memo"] + stats["hits"]
        assert stats["probes"] == stats["hits"] + stats["admissions"]
        lines = [e for e in memo.trial + memo.kept if e is not None]
        assert len(lines) == counts["admissions"] - counts["replaced"] - counts["drops"]
        stats["lines"] = len(lines)
        stats["retained"] = sum(len(e[1]) for e in lines)
        yield name, stats


def main():
    fields = ("direct memo lru direct_bytes memo_bytes lru_bytes probes hits "
              "equal equal_bytes failed failed_bytes blocked admissions replaced "
              "promotions drops lines retained").split()
    print("function phase", *fields)
    for fn, build in ((smooth, image), (separators, csv), (earnings, jobs)):
        for name, stats in compare(fn, phases(build)):
            print(fn.__name__, name, *(stats[f] for f in fields))

    # Late mismatch at a fixed length, with identical sampled bytes.
    clones = [b'x' * 254 + bytes((i, 0)) for i in range(96)]
    # Each exact repeat is separated by eight other keys in the same set.
    cycle = [image(8 * (i % 9)) for i in range(90)]
    # Interleave an eight-row working set with scans larger than the LRU.
    bursts = []
    for j in range(5):
        bursts.extend(image(i % 8) for i in range(32))
        bursts.extend(image(8 + 32 * j + i) for i in range(32))
    for name, inputs in (("near", clones), ("cycle", cycle), ("bursts", bursts)):
        for _, stats in compare(smooth, [(name, inputs)]):
            print("smooth", name, *(stats[f] for f in fields))


if __name__ == "__main__":
    main()
