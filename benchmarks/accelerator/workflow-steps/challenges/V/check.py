"""Check all answers by composing exact power-of-two walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def compose(nxt, cost, queries):
    # A block records the destination and charge for every possible start.
    # Compose two copies of the same block to double its length.
    jump, charge = nxt, cost
    positions = [x for x, _ in queries]
    totals = [0] * len(queries)
    largest = max((steps for _, steps in queries), default=0)
    block = 1
    while block <= largest:
        for i, (_, steps) in enumerate(queries):
            if steps & block:
                x = positions[i]
                totals[i] += charge[x]
                positions[i] = jump[x]
        block *= 2
        if block <= largest:
            charge = tuple(c + charge[y] for c, y in zip(charge, jump))
            jump = tuple(jump[y] for y in jump)
    return tuple(zip(positions, totals))


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert all(type(part) is tuple for part in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(y) is int and 0 <= y < n for y in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    assert len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair)
        assert 0 <= pair[0] < n
    assert all(0 <= steps <= 10**15 for _, steps in queries)

    # Check the entire sequence first, including repeated query positions.
    actual = compose(nxt, cost, queries)
    assert actual == expected, (label, actual, expected)
    for (x, steps), answer in zip(queries, expected):
        if steps <= 64:
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            assert answer == (x, total), (label, answer, x, total)


def main():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    tables = {}
    duplicates = False
    for case in items:
        validate(case)
        label, _, _, queries, expected = case
        assert label not in tables
        if label == "four steps":
            assert sum(k for _, k in queries) == 4
            assert queries[1] == queries[3] and expected[1] == expected[3]
        tables[label] = dict(zip(queries, expected))
        duplicates |= len(tables[label]) < len(queries)
    assert duplicates
    assert any(k == 10**15 for _, _, _, queries, _ in items for _, k in queries)
    assert any(t < -(2**63) for _, _, _, _, results in items for _, t in results)
    entry = tables["charge at entry"]
    assert entry[0, 3] == (3, 79)
    assert entry[0, 4] == (4, -999921)
    assert entry[0, 6] == (3, 77)
    assert tables["exact cancellation"][0, 2000001] == (1, 0)
    assert tables["exact cancellation"][3, 1500001] == (4, 0)
    for x, loss in enumerate((-1, 0, -999980, 1)):
        assert tables["equal lengths"][x, 10**15] == (x, loss * (10**15 // 4))
    # On each unequal ring, a whole turn costs exactly -1. The first
    # charge after returning depends on which end of the ring we started at.
    unequal = tables["unequal periods"]
    base = 0
    for length in (2, 7, 16, 17, 31):
        turns = (10**15 - 1) // length
        full = turns * length
        for x, first in ((base, -1000000), (base + length - 1, 999999)):
            assert unequal[x, full] == (x, -turns)
            assert unequal[x, full + 1][1] == first - turns
        base += length


if __name__ == "__main__":
    main()
