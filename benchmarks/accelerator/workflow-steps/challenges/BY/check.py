"""Verify each ordered answer from the transitions alone."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def replay(nxt, cost, state, remaining):
    # Mark the time and counter on arrival. Once a state recurs, the
    # elapsed moves and accumulated difference give one complete lap.
    seen = {}
    total = 0
    while remaining and state not in seen:
        seen[state] = remaining, total
        total += cost[state]
        state = nxt[state]
        remaining -= 1
    if remaining:
        previous, before = seen[state]
        laps, remaining = divmod(remaining, previous - remaining)
        total += laps * (total - before)
        for _ in range(remaining):
            total += cost[state]
            state = nxt[state]
    return state, total


def pair(value):
    assert type(value) is tuple and len(value) == 2
    assert type(value[0]) is int and type(value[1]) is int
    return value


def check():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    labels = set()
    graphs = set()
    counts = set()
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, nxt, cost, queries, expected = record
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert all(type(t) is tuple for t in (nxt, cost, queries, expected))
        assert 1 <= len(nxt) == len(cost) <= 6000
        assert len(queries) == len(expected) <= 64
        assert all(type(v) is int and 0 <= v < len(nxt) for v in nxt)
        assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
        assert (nxt, cost, queries) not in graphs
        graphs.add((nxt, cost, queries))
        for index, request in enumerate(queries):
            start, steps = pair(request)
            assert 0 <= start < len(nxt) and 0 <= steps <= 10**15
            counts.add(steps)
            result = pair(expected[index])
            assert 0 <= result[0] < len(nxt)
            assert result == replay(nxt, cost, start, steps), (label, index, request)
        # Restore the submitted order after answering the same requests
        # in reverse, retaining every duplicate.
        backward = tuple(replay(nxt, cost, *q) for q in reversed(queries))
        assert backward[::-1] == expected

    assert {0, 1, 2, 10**15 - 1, 10**15} <= counts
    assert any(sum(k for _, k in row[3]) <= 5 for row in records)
    assert any(len(set(row[3])) < len(row[3]) for row in records)
    assert any(abs(amount) > 2**63 for row in records for _, amount in row[4])
    _, swap, costs, requests, answers = records[5]
    _, latch, other_costs, other_requests, other_answers = records[6]
    assert len(swap) == len(latch)
    assert [i for i in range(len(swap)) if swap[i] != latch[i]] == [1]
    assert costs == other_costs and requests == other_requests
    assert answers != other_answers
    for (start, steps), a, b in zip(requests, answers, other_answers):
        # They agree through arrival at state 1, then diverge on departure.
        first_change = start // 2 + 2 - (start & 1)
        assert (a == b) == (steps < first_change)
    print("Verified", len(records), "cases and", sum(len(r[3]) for r in records), "ordered answers")


if __name__ == "__main__":
    check()
