"""Verify a single cycle and recompute charges from the exposed graph."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def inverse_cycle(nxt):
    # Starting at state zero must visit every state once before returning.
    inverse = [-1] * len(nxt)
    x = 0
    for _ in range(len(nxt)):
        dest = nxt[x]
        assert inverse[dest] == -1
        inverse[dest] = x
        x = dest
    assert x == 0 and min(inverse) >= 0
    return inverse


def recompute(nxt, cost, queries):
    n = len(nxt)
    inverse = inverse_cycle(nxt)
    lap = sum(cost)
    answers = []
    for start, steps in queries:
        # Round to the nearest number of whole turns from this start.
        # A negative balance of steps undoes charges in reverse order.
        turns = (steps + n // 2) // n
        left = steps - turns * n
        assert abs(left) <= n // 2
        x = start
        total = turns * lap
        while left > 0:
            total += cost[x]
            x = nxt[x]
            left -= 1
        while left < 0:
            x = inverse[x]
            total -= cost[x]
            left += 1
        if steps <= 128:
            literal = 0
            y = start
            for _ in range(steps):
                literal += cost[y]
                y = nxt[y]
            assert (x, total) == (y, literal)
        answers.append((x, total))
    return tuple(answers)


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    labels = set()
    short = huge = positive = negative = False
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, nxt, cost, queries, expected = record
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 32 and label not in labels
        labels.add(label)
        assert all(type(part) is tuple for part in (nxt, cost, queries, expected))
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(x) is int and 0 <= x < n for x in nxt)
        assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
        assert 1 <= len(queries) <= 64 and len(expected) == len(queries)
        for pair in queries + expected:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int and 0 <= pair[0] < n
        assert all(0 <= steps <= 10**15 for _, steps in queries)
        assert len({x for x, _ in queries}) == len(queries)
        assert expected == recompute(nxt, cost, queries), label
        short |= sum(steps for _, steps in queries) <= 10
        huge |= any(steps == 10**15 for _, steps in queries)
        positive |= any(total >= 2**63 for _, total in expected)
        negative |= any(total < -(2**63) for _, total in expected)
        if label == "wrap neighbours":
            assert expected[1:4] == ((5, 5), (4, -31), (10, -10))
        elif label == "common destination":
            assert len({end for end, _ in expected}) == 1
            assert len({charge for _, charge in expected}) == len(expected)
        elif label == "full turns for all":
            assert tuple(x for x, _ in queries) == tuple(x for x, _ in expected)
            assert len({charge for _, charge in expected}) == 1
    assert short and huge and positive and negative


if __name__ == "__main__":
    main()
