"""Check cycle boundaries independently with graph peeling and composition."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def check_schema(nxt, cost, queries, expected):
    assert all(type(items) is tuple for items in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(value) is int and -1000000 <= value <= 1000000 for value in cost)
    assert 1 <= len(queries) <= 64 and len(queries) == len(expected)
    for items in (queries, expected):
        for pair in items:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and 0 <= pair[0] < n
            assert type(pair[1]) is int
    assert all(0 <= steps <= 10**15 for _, steps in queries)


def tail_lengths(nxt):
    # Remove incoming trees until only cycles remain. Reversing the
    # removal order makes every successor's depth available first.
    incoming = [0] * len(nxt)
    for target in nxt:
        incoming[target] += 1
    order = [x for x, degree in enumerate(incoming) if not degree]
    for x in order:
        target = nxt[x]
        incoming[target] -= 1
        if incoming[target] == 0:
            order.append(target)
    depths = [0] * len(nxt)
    for x in reversed(order):
        depths[x] = depths[nxt[x]] + 1
    return depths


def compose(nxt, cost, queries):
    # Keep one block length at a time. No cycle positions or lap costs
    # are needed, even for a query with a quadrillion steps.
    states = [x for x, _ in queries]
    totals = [0] * len(queries)
    jump, gain = nxt, cost
    bit = 1
    longest = max(steps for _, steps in queries)
    while bit <= longest:
        for i, (_, steps) in enumerate(queries):
            if steps & bit:
                x = states[i]
                totals[i] += gain[x]
                states[i] = jump[x]
        bit *= 2
        if bit <= longest:
            gain = tuple(gain[i] + gain[j] for i, j in enumerate(jump))
            jump = tuple(jump[j] for j in jump)
    return tuple(zip(states, totals))


def check_entrances(nxt, cost, queries, expected):
    depths = tail_lengths(nxt)
    answers = dict(zip(queries, expected))
    assert len(answers) < len(queries)
    for start in {x for x, _ in queries}:
        depth = depths[start]
        entry, total = answers[start, depth]
        assert depths[entry] == 0
        if depth:
            last, before = answers[start, depth - 1]
            assert depths[last] == 1
            assert (entry, total) == (nxt[last], before + cost[last])
        else:
            assert (entry, total) == (start, 0)
        assert answers[start, depth + 1] == (nxt[entry], total + cost[entry])


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    labels, graphs = set(), set()
    horizons, balances = [], []
    for item in records:
        assert type(item) is tuple and len(item) == 5
        label, nxt, cost, queries, expected = item
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        check_schema(nxt, cost, queries, expected)
        assert (nxt, cost) not in graphs
        graphs.add((nxt, cost))
        calculated = compose(nxt, cost, queries)
        assert calculated == expected, label
        check_entrances(nxt, cost, queries, expected)
        horizons.append(max(steps for _, steps in queries))
        balances.extend(value for _, value in expected)
    assert min(horizons) <= 3 and max(horizons) == 10**15
    assert min(balances) < -(1 << 63) and max(balances) >= 1 << 63
    _, nxt, _, queries, expected = records[-1]
    answers = dict(zip(queries, expected))
    entry = answers[0, tail_lengths(nxt)[0]][0]
    assert answers[0, 10**15][0] == entry
    assert answers[0, 10**15 - 1][0] != entry


if __name__ == "__main__":
    main()
