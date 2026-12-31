"""Independent walk verification by composing powers of the transition."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def doubled(nxt, cost, queries):
    # Keep just the current power. Applying a set bit charges its whole
    # block at the current position before moving to the block endpoint.
    states = [s for s, _ in queries]
    totals = [0] * len(queries)
    jump, charge = nxt, cost
    bits = max(k for _, k in queries).bit_length()
    for bit in range(bits):
        for i, (_, count) in enumerate(queries):
            if count & (1 << bit):
                source = states[i]
                totals[i] += charge[source]
                states[i] = jump[source]
        if bit + 1 < bits:
            charge = tuple(a + charge[j] for a, j in zip(charge, jump))
            jump = tuple(jump[j] for j in jump)
    return tuple(zip(states, totals))


def check_shape(nxt):
    degree = [0] * len(nxt)
    for successor in nxt:
        degree[successor] += 1
    assert degree.count(0) == 1 and degree.count(2) == 1
    start = degree.index(0)
    positions = [-1] * len(nxt)
    x = start
    for i in range(len(nxt)):
        assert positions[x] == -1
        positions[x] = i
        x = nxt[x]
    assert degree[x] == 2
    tail = positions[x]
    period = len(nxt) - tail
    assert tail > 2000 and 1 <= period <= 7
    return start, tail, period


def check_case(item):
    assert type(item) is tuple and len(item) == 5
    label, nxt, cost, queries, expected = item
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 32
    assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert 1 <= len(queries) == len(expected) <= 64
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and 0 <= pair[0] < n
    assert all(0 <= k <= 10**15 for _, k in queries)
    start, length, period = check_shape(nxt)
    observed = doubled(nxt, cost, queries)
    for request, wanted, result in zip(queries, expected, observed, strict=True):
        assert wanted == result, (label, request, wanted, result)
        x, steps = request
        if steps <= 2*n:
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            assert (x, total) == wanted
    steps_from_start = {k for s, k in queries if s == start}
    fence = {length-1, length, length+1, length+period} <= steps_from_start
    return period, fence


def main():
    entries = tuple(cases())
    assert len(entries) == 8
    labels, periods, totals = set(), set(), set()
    boundary = repeated = control = False
    huge = 0
    for item in entries:
        period, fence = check_case(item)
        label, _, _, queries, answers = item
        assert label not in labels
        labels.add(label)
        periods.add(period)
        boundary |= fence
        repeated |= len(set(queries)) < len(queries)
        control |= sum(k for _, k in queries) <= 10
        huge += any(k == 10**15 for _, k in queries)
        totals.update(value for _, value in answers)
    assert boundary and repeated and control and huge == 7
    assert {1, 2, 3, 4, 5, 7} <= periods
    assert {0, 2**63-1, 2**63} <= totals and min(totals) < -(2**63)
    print("Verified eight tails and", sum(len(case[3]) for case in entries), "ordered queries")


if __name__ == "__main__":
    main()
