"""Reconstruct individual orbits independently of the analytic expectations."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def trace(start, nxt, cost):
    seen = {}
    path = []
    prefix = [0]
    state = start
    while state not in seen:
        seen[state] = len(path)
        path.append(state)
        prefix.append(prefix[-1] + cost[state])
        state = nxt[state]
    entry = seen[state]
    return path, prefix, entry


def reduce_walk(orbit, steps):
    path, prefix, entry = orbit
    if steps < len(path):
        return path[steps], prefix[steps]
    turns, extra = divmod(steps - entry, len(path) - entry)
    amount = turns * (prefix[-1] - prefix[entry])
    return path[entry + extra], amount + prefix[entry + extra]


def verify(case):
    label, nxt, cost, queries, expected = case
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 0 < len(label) <= 40
    assert type(nxt) is tuple and 1 <= len(nxt) <= 6000
    assert type(cost) is tuple and len(cost) == len(nxt)
    assert all(type(x) is int and 0 <= x < len(nxt) for x in nxt)
    assert all(type(w) is int and abs(w) <= 1000000 for w in cost)
    assert type(queries) is tuple and 1 <= len(queries) <= 64
    assert type(expected) is tuple and len(expected) == len(queries)
    orbits = {}
    components = {}
    computed = []
    for pair, answer in zip(queries, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in pair + answer)
        start, steps = pair
        assert 0 <= start < len(nxt) and 0 <= steps <= 10**15
        assert 0 <= answer[0] < len(nxt)
        if start not in orbits:
            orbit = trace(start, nxt, cost)
            orbits[start] = orbit
            path, _, entry = orbit
            # The minimum cycle vertex identifies a component regardless
            # of where its cycle was first reached.
            representative = min(path[entry:])
            for x in path:
                components.setdefault(cost[x], set()).add(representative)
        actual = reduce_walk(orbits[start], steps)
        if steps <= 32:
            state, total = start, 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            assert actual == (state, total)
        assert actual == answer, (label, pair, answer, actual)
        computed.append(actual)
    assert tuple(computed) == expected
    assert any(len(group) >= 2 for group in components.values())


def check():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    labels = set()
    totals = set()
    lengths = set()
    duplicate = False
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        verify(case)
        label, _, _, queries, expected = case
        assert label not in labels
        labels.add(label)
        totals.update(total for _, total in expected)
        lengths.update(k for _, k in queries)
        duplicate |= len(set(queries)) < len(queries)
    assert duplicate and {0, 1, 10**15} <= lengths
    assert {-2**63 - 1, -2**63, 2**63 - 1, 2**63} <= totals


if __name__ == "__main__":
    check()
