"""Verify ordered walk answers without using the authored route coordinates."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def doubled(nxt, cost, queries):
    # Maintain the endpoint and charge for exactly one power of two.
    # Compose each selected power onto the state reached by earlier ones.
    positions = [start for start, _ in queries]
    totals = [0] * len(queries)
    last = max((count for _, count in queries), default=0)
    block = 1
    while block <= last:
        for i, (_, steps) in enumerate(queries):
            if steps & block:
                state = positions[i]
                totals[i] += cost[state]
                positions[i] = nxt[state]
        block *= 2
        if block <= last:
            cost = tuple(a + cost[b] for a, b in zip(cost, nxt))
            nxt = tuple(nxt[b] for b in nxt)
    return tuple(zip(positions, totals))


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    assert 0 < len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert 0 <= pair[0] < n
    assert all(0 <= steps <= 10**15 for _, steps in queries)
    oracle = doubled(nxt, cost, queries)
    for i, (got, want) in enumerate(zip(oracle, expected)):
        assert got == want, (label, i, queries[i], got, want)
    return label, expected


def check():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    answers = dict(validate(case) for case in items)
    assert len(answers) == 8
    assert len({case[1] for case in items}) == 8
    assert any(sum(k for _, k in case[3]) <= 10 for case in items)
    assert any(k == 10**15 for case in items for _, k in case[3])
    assert any(len(set(case[3])) < len(case[3]) for case in items)
    assert min(total for replies in answers.values() for _, total in replies) < -2**63
    assert max(total for replies in answers.values() for _, total in replies) > 2**63

    # The first 4,096 steps are free. The next two charge 999983 and -1000000.
    assert answers["entry-seam"][:6] == (
        (4096, 0), (4097, 999983), (4098, -17),
        (4101, -3), (4097, 16), (4098, -999984))
    balanced = answers["zero-net-lap"]
    assert balanced[1] == balanced[-1]
    assert balanced[2][1] - balanced[1][1] == 1000000
    newer, earlier = answers["repeated-fees"][-2:]
    assert newer[0] != earlier[0] and newer[1] - earlier[1] == 8
    entries = answers["split-entrances"]
    assert entries[7][0] == entries[9][0] and entries[7][1] != entries[9][1]


if __name__ == "__main__":
    check()
