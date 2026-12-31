"""Check the input contract and bound joins using grouped row counts."""

from collections import Counter
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_shape(batch, n):
    assert type(batch) is tuple and len(batch) == 3
    tables, edges, group = batch
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 3), (0, 3, 1), (1, 2, 1), (2, 2, 3))
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2


def check_counts(tables):
    ledger, stages, decks, visits, benches = tables

    choices = Counter(port for _, port, _, _ in visits)
    basic = Counter(port for _, port, option, _ in visits if option == 0)
    assert basic.keys() == choices.keys() and set(basic.values()) == {1}
    assert max(choices.values()) <= 3 and choices[0] == 1
    by_route = Counter()
    lengths = Counter()
    for _, leg, port, route in stages:
        lengths[route] += 1
        assert leg == lengths[route] <= 5
        assert choices[port] >= 1
        by_route[route] += choices[port]
    assert all(leg == lengths[route] for _, leg, port, route in stages if port == 0)
    assert sum(1 for _, _, port, _ in stages if port == 0) == len(lengths)

    blocks = Counter(deck for _, _, _, deck in benches)
    assert all(places in (1, 2) for places, _, _, _ in benches)
    assert len(blocks) == len(decks) and max(blocks.values()) <= 12
    assert max(Counter(vessel for _, vessel, _, _ in decks).values()) <= 2
    by_vessel = Counter()
    for _, vessel, deck, _ in decks:
        assert blocks[deck] > 0
        by_vessel[vessel] += blocks[deck]

    # Reversals cancel weight but still add complete choices.
    total = 0
    for i, (delta, week, route, vessel) in enumerate(ledger):
        assert delta in (-1, 1)
        if delta == -1:
            assert i > 0 and ledger[i - 1] == (1, week, route, vessel)
        assert 1 <= by_route[route] <= 15
        assert 1 <= by_vessel[vessel] <= 24
        total += by_route[route] * by_vessel[vessel]
    n = len(ledger)
    assert n <= total <= 360 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000


def main():
    for seed in (0, 1, 29, 1049):
        for n in (1, 2, 3, 4, 7, 25, 1024, 8192):
            batch = generate(seed, n)
            check_shape(batch, n)
            assert batch == generate(seed, n)
            check_counts(batch[0])
    assert generate(0, 25) != generate(1, 25)
    for n in (0, -1, 8193, True):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("invalid input size accepted")


if __name__ == "__main__":
    main()
