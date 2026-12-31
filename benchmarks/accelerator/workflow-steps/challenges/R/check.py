"""Reconstruct the walks using exact powers of the one-step transition."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def powers(nxt, cost, queries):
    # Squaring the current jump concatenates two adjacent cost intervals.
    # Keep just the power needed by the current bit of each request.
    states = [start for start, _ in queries]
    totals = [0] * len(queries)
    largest = max(steps for _, steps in queries)
    bit = 1
    while bit <= largest:
        for i, (_, steps) in enumerate(queries):
            if steps & bit:
                x = states[i]
                totals[i] += cost[x]
                states[i] = nxt[x]
        bit *= 2
        if bit <= largest:
            cost = tuple(a + cost[y] for a, y in zip(cost, nxt))
            nxt = tuple(nxt[y] for y in nxt)
    return tuple(zip(states, totals))


def periods(nxt):
    seen = [False] * len(nxt)
    for start in range(len(nxt)):
        if seen[start]:
            continue
        rank = {}
        x = start
        while not seen[x]:
            rank[x] = len(rank)
            seen[x] = True
            x = nxt[x]
        if x in rank:
            yield len(rank) - rank[x]


def pair(item, n):
    assert type(item) is tuple and len(item) == 2
    assert all(type(x) is int for x in item)
    assert 0 <= item[0] < n


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    labels = set()
    lengths = []
    huge = cheap = repeated = False
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, nxt, cost, queries, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(x) is int and 0 <= x < n for x in nxt)
        assert all(type(c) is int and abs(c) <= 1000000 for c in cost)
        assert 1 <= len(queries) == len(expected) <= 64
        lengths.extend(periods(nxt))
        for query, answer in zip(queries, expected):
            pair(query, n)
            pair(answer, n)
            x, steps = query
            assert 0 <= steps <= 10**15
            huge |= steps == 10**15
            if steps <= 16:
                total = 0
                for _ in range(steps):
                    total += cost[x]
                    x = nxt[x]
                assert (x, total) == answer, (label, query)
        # Check every position and its duplicate independently.
        assert powers(nxt, cost, queries) == expected, label
        cheap |= sum(k for _, k in queries) < 32
        repeated |= len(set(queries)) < len(queries)
    assert huge and cheap and repeated
    assert len(lengths) == 9
    for p in lengths:
        assert p > 2000 and all(p % k != 0 for k in range(2, isqrt(p) + 1))
    print("Verified eight ordered batches with nine prime-length cycles")


if __name__ == "__main__":
    main()
