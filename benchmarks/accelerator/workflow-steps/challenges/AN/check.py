"""Independent verification by composing exact blocks of consecutive steps."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def check_shape(nxt, cost, queries, expected):
    assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    assert len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and 0 <= pair[0] < n
        assert type(pair[1]) is int
    assert all(0 <= steps <= 10**15 for _, steps in queries)


def by_blocks(nxt, cost, queries):
    # One block of length 2b is the composition of two adjacent b-blocks.
    # Keep only the current transition and charge tables.
    current = [s for s, _ in queries]
    totals = [0] * len(queries)
    longest = max((k for _, k in queries), default=0)
    width = 1
    while width <= longest:
        for j, (_, steps) in enumerate(queries):
            if steps & width:
                x = current[j]
                totals[j] += cost[x]
                current[j] = nxt[x]
        width *= 2
        if width <= longest:
            cost = tuple(a + cost[b] for a, b in zip(cost, nxt))
            nxt = tuple(nxt[b] for b in nxt)
    return tuple(zip(current, totals))


def verify_neighbors(nxt, cost, queries, expected):
    seen = {}
    for query, answer in zip(queries, expected):
        assert seen.setdefault(query, answer) == answer
        start, steps = query
        if steps <= 32:
            state, charge = start, 0
            for _ in range(steps):
                charge += cost[state]
                state = nxt[state]
            assert (state, charge) == answer
    for (start, k), (end, total) in seen.items():
        if (start, k + 1) in seen:
            assert seen[start, k + 1] == (nxt[end], total + cost[end])


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    labels = set()
    shortest = 10**15
    longest = 0
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, nxt, cost, queries, expected = record
        assert type(label) is str and 1 <= len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        check_shape(nxt, cost, queries, expected)
        assert by_blocks(nxt, cost, queries) == expected, label
        verify_neighbors(nxt, cost, queries, expected)
        for _, steps in queries:
            shortest = min(shortest, steps)
            longest = max(longest, steps)
    assert shortest == 0 and longest == 10**15


if __name__ == "__main__":
    main()
