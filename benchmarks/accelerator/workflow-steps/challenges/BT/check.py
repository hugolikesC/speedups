"""Validate every walk and compare with independent orbit tracing."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def trace(nxt, cost, start, steps):
    state = start
    total = 0
    seen = {}
    # Every checkpoint is recorded before charging its state.
    while steps and state not in seen:
        seen[state] = (steps, total)
        total += cost[state]
        state = nxt[state]
        steps -= 1
    if steps:
        previous, credit = seen[state]
        cycles, remainder = divmod(steps, previous - steps)
        total += cycles * (total - credit)
        for _ in range(remainder):
            total += cost[state]
            state = nxt[state]
    return state, total


def validate_pairs(rows, n):
    assert type(rows) is tuple and len(rows) <= 64
    for pair in rows:
        assert type(pair) is tuple and len(pair) == 2
        state, value = pair
        assert type(state) is int and 0 <= state < n
        assert type(value) is int


def check():
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    labels = set()
    totals = set()
    lengths = set()
    for case in suite:
        assert type(case) is tuple and len(case) == 5
        label, nxt, cost, queries, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(nxt) is type(cost) is tuple
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(x) is int and 0 <= x < n for x in nxt)
        assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
        validate_pairs(queries, n)
        validate_pairs(expected, n)
        assert len(queries) == len(expected)
        for rank, ((start, steps), pair) in enumerate(zip(queries, expected)):
            assert 0 <= steps <= 10**15
            assert abs(pair[1]) <= steps * 1000000
            assert trace(nxt, cost, start, steps) == pair, (label, rank)
            lengths.add(steps)
            totals.add(pair[1])
    assert {0, 1, 10**15} <= lengths and max(totals) == 10**21
    for bits in (63, 64):
        assert {2**bits + delta for delta in (-1, 0, 1)} <= totals


if __name__ == "__main__":
    check()
