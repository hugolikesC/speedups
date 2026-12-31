"""Verify every answer from the transitions alone."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def replay(nxt, cost, state, left):
    # A repeated state marks a complete lap. Skip the remaining whole
    # laps, then execute the residual steps from that same state.
    seen = {}
    total = 0
    while left and state not in seen:
        seen[state] = left, total
        total += cost[state]
        state = nxt[state]
        left -= 1
    if left:
        previous_left, previous_total = seen[state]
        period = previous_left - left
        turns, left = divmod(left, period)
        total += turns * (total - previous_total)
        for _ in range(left):
            total += cost[state]
            state = nxt[state]
    return state, total


def check_pair(pair, n):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is type(pair[1]) is int
    assert 0 <= pair[0] < n


def main():
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    labels = set()
    steps_seen = set()
    totals = []
    for case in suite:
        assert type(case) is tuple and len(case) == 5
        label, nxt, cost, queries, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(t) is int and 0 <= t < n for t in nxt)
        assert all(type(c) is int and abs(c) <= 1_000_000 for c in cost)
        assert any(i == nxt[i] and cost[i] == 0 for i in range(n))
        assert len(queries) == len(expected) <= 64
        for i, (query, answer) in enumerate(zip(queries, expected)):
            check_pair(query, n)
            check_pair(answer, n)
            start, steps = query
            assert 0 <= steps <= 10**15
            observed = replay(nxt, cost, start, steps)
            assert answer == observed, (label, i, query, answer, observed)
            steps_seen.add(steps)
            totals.append(answer[1])
    assert {0, 1, 10**15} <= steps_seen
    assert min(totals) < -(2**63) and max(totals) >= 2**63
    print(f"Verified {len(totals)} ordered answers in {len(suite)} cases.")


if __name__ == "__main__":
    main()
