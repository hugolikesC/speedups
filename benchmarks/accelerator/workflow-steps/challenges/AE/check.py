"""Verify complete ordered replies with independent transition doubling."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def doubled(nxt, cost, queries):
    states = [x for x, _ in queries]
    amounts = [0] * len(queries)
    targets, charges = nxt, cost
    bit = 1
    limit = max(k for _, k in queries)
    while bit <= limit:
        for q, (_, steps) in enumerate(queries):
            if steps & bit:
                x = states[q]
                amounts[q] += charges[x]
                states[q] = targets[x]
        bit *= 2
        if bit <= limit:
            charges = tuple(a + charges[y] for a, y in zip(charges, targets))
            targets = tuple(targets[y] for y in targets)
    return tuple(zip(states, amounts))


def verify(sample):
    assert type(sample) is tuple and len(sample) == 5
    label, nxt, cost, queries, expected = sample
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 32
    assert all(type(t) is tuple for t in sample[1:])
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert 1 <= len(queries) == len(expected) <= 64
    incoming = [0] * n
    for x in nxt:
        assert type(x) is int and 0 <= x < n
        incoming[x] += 1
    assert min(incoming) == 0 and max(incoming) >= 3
    assert all(type(x) is int and abs(x) <= 1000000 for x in cost)
    for pairs in (queries, expected):
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int
            assert 0 <= pair[0] < n
    assert all(0 <= k <= 10**15 for _, k in queries)
    assert doubled(nxt, cost, queries) == expected, label

    seen = {}
    for (start, k), answer in zip(queries, expected):
        assert seen.setdefault((start, k), answer) == answer
        if k <= 32:
            pos, value = start, 0
            for _ in range(k):
                pos, value = nxt[pos], value + cost[pos]
            assert (pos, value) == answer
    return seen


def check():
    replies = {}
    total = 0
    for sample in cases():
        seen = verify(sample)
        label = sample[0]
        assert label not in replies
        if label == "short spokes":
            assert sum(k for _, k in sample[3]) == 6
        replies[label] = seen
        total += len(sample[3])
    assert len(replies) == 8
    boundary = replies["last tail edge"]
    for x in (3005, 3333):
        assert tuple(boundary[x, k][0] for k in (3000, 3001, 3002, 3006)) == (5, 4, 0, 4)
    sinks = replies["paired sinks"]
    assert sinks[0, 10**15] == (0, -(10**21))
    assert sinks[1, 10**15] == (1, 10**21)
    print("Passed eight cases with", total, "ordered answers.")


if __name__ == "__main__":
    check()
