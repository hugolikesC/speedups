"""Independent verification by detecting a repeated state on each walk."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(nxt, cost, state, steps):
    remaining = steps
    total = 0
    first = {}
    while remaining:
        if state in first:
            earlier, subtotal = first[state]
            period = earlier - remaining
            laps, remaining = divmod(remaining, period)
            total += laps * (total - subtotal)
            break
        first[state] = (remaining, total)
        total += cost[state]
        state = nxt[state]
        remaining -= 1
    assert len(first) <= len(nxt) and remaining < len(nxt)
    for _ in range(remaining):
        total += cost[state]
        state = nxt[state]
    return state, total


def pair(row):
    assert type(row) is tuple and len(row) == 2
    assert type(row[0]) is int and type(row[1]) is int
    return row


def main():
    entries = tuple(cases())
    assert len(entries) == 8 and entries == tuple(cases())
    labels = set()
    totals = []
    largest_steps = []
    for index, case in enumerate(entries):
        assert type(case) is tuple and len(case) == 5
        label, nxt, cost, queries, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert all(case[1:4] != old[1:4] for old in entries[:index])
        assert all(type(seq) is tuple for seq in (nxt, cost, queries, expected))
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(x) is int and 0 <= x < n for x in nxt)
        assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
        assert min(cost) < 0 < max(cost)
        assert 1 <= len(queries) == len(expected) <= 64
        for i, request in enumerate(queries):
            start, steps = pair(request)
            end, total = pair(expected[i])
            assert 0 <= start < n and 0 <= steps <= 10**15
            assert 0 <= end < n and abs(total) <= steps * 1000000
            assert reference(nxt, cost, start, steps) == (end, total), (label, i)
            totals.append(total)
        largest_steps.append(max(k for _, k in queries))

    assert min(largest_steps) == 1 and max(largest_steps) == 10**15
    assert -(2**63) in totals and min(totals) < -(2**63) and max(totals) >= 2**63
    print(f"Verified all eight cases and {len(totals)} ordered replies.")


if __name__ == "__main__":
    main()
