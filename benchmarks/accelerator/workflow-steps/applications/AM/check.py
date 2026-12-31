"""Check graph and request invariants and replay small dispatches."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate, direct


def reference(nxt, cost, queries):
    result = []
    for start, count in queries:
        assert 0 <= count <= 100
        ledger = []
        current = start
        while len(ledger) < count:
            ledger.append(cost[current])
            current = nxt[current]
        result.append((current, sum(ledger)))
    return tuple(result)


def validate(inputs, n, m, horizon):
    assert type(inputs) is tuple and len(inputs) == 3
    nxt, cost, queries = inputs
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    # The largest duplex job saves 96 sheets on each of six copies.
    assert all(type(x) is int and -3 <= x <= 575 for x in cost)
    if m:
        assert queries[0][1] == horizon
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon


def replay(inputs):
    expected = reference(*inputs)
    actual = direct(*inputs)
    assert type(actual) is tuple and actual == expected
    for answer in actual:
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in answer)


def stable(seed, n, m, horizon, alternate):
    first = generate(seed, n, m, horizon)
    validate(first, n, m, horizon)
    second = generate(seed, n, m, alternate)
    validate(second, n, m, alternate)
    assert first == generate(seed, n, m, horizon)
    assert first[:2] == second[:2]
    assert tuple(x for x, _ in first[2]) == tuple(x for x, _ in second[2])
    return first


def main():
    # Rush ticket 0 prints two duplex copies of five pages on plain stock.
    # Ticket 1 prints eight duplex pages and switches to card. Ticket 2
    # prints simplex on card and switches back. Both changes use two sheets.
    hand = ((1, 2, 1), (3, 1, -3), ((0, 0), (0, 1), (0, 4), (1, 2), (2, 3), (0, 4)))
    assert direct(*hand) == ((0, 0), (1, 3), (2, 2), (1, -2), (1, -5), (2, 2))
    replay(hand)

    for i in range(252):
        n = (1, 2, 5, 16, 29, 64, 117, 191, 673)[i % 9]
        m = (0, 1, 4, 11, 25)[i % 5]
        horizon = (0, 1, 2, 7, 18, 39, 79)[i % 7]
        replay(stable(5017*i + 1, n, m, horizon, 87 - horizon))

    # Inspect only the generated shape at very long horizons.
    large = stable(764, 2048, 256, 10**15, 0)
    nxt, cost, queries = large
    assert len(set(nxt)) < len(nxt) and sum(i != j for i, j in enumerate(nxt)) > 1
    assert min(cost) < 0 < max(cost)
    assert len({x for x, _ in queries}) > 1 and len({k for _, k in queries}) > 1
    varied = generate(765, 2048, 256, 10**15)
    validate(varied, 2048, 256, 10**15)
    assert all(x != y for x, y in zip(large, varied))
    print("Verified 252 small cases, the hand example and long-horizon generation")


if __name__ == "__main__":
    main()
