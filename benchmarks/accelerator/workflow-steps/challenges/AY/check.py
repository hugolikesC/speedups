"""Check analytic cases by tracing each requested orbit independently."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(nxt, cost, x, steps):
    seen = {}
    paid = 0
    while steps and x not in seen:
        seen[x] = steps, paid
        paid += cost[x]
        x = nxt[x]
        steps -= 1
    if steps:
        previous_steps, previous_cost = seen[x]
        turns, steps = divmod(steps, previous_steps - steps)
        paid += turns * (paid - previous_cost)
        for _ in range(steps):
            paid += cost[x]
            x = nxt[x]
    return x, paid


def schema(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    n = len(nxt)
    assert type(nxt) is tuple and type(cost) is tuple
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in cost)
    assert type(queries) is tuple and type(expected) is tuple
    assert len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and 0 <= pair[0] < n
        assert type(pair[1]) is int
    assert all(0 <= steps <= 10**15 for _, steps in queries)


def compact(nxt, cost, queries):
    live = set()
    for x, _ in queries:
        while x not in live:
            live.add(x)
            x = nxt[x]
    assert len(live) < len(nxt)
    # Check both directions of separation before dropping inactive states.
    assert all((x in live) == (y in live) for x, y in enumerate(nxt))
    ids = sorted(live)
    rank = {x: i for i, x in enumerate(ids)}
    links = tuple(rank[nxt[x]] for x in ids)
    charges = tuple(cost[x] for x in ids)
    for x, steps in queries:
        y, amount = reference(links, charges, rank[x], steps)
        yield ids[y], amount


def check():
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    tagged = {}
    horizons = set()
    for case in suite:
        schema(case)
        label, nxt, cost, queries, expected = case
        assert label not in tagged
        tagged[label] = case
        horizons.update(k for _, k in queries)
        traced = tuple(reference(nxt, cost, x, k) for x, k in queries)
        assert expected == traced, (label, expected, traced)
        assert tuple(compact(nxt, cost, queries)) == expected, label
    assert {0, 1, 10**15} <= horizons
    chain, ring = tagged["dormant-tail"], tagged["dormant-ring"]
    assert chain[3:] == ring[3:]
    assert chain[1] != ring[1] and chain[2] != ring[2]
    assert len(chain[1]) == len(ring[1])
    active = {x for x, _ in chain[3]}
    assert len(active) == 5
    for x in active:
        assert chain[1][x] == ring[1][x] and chain[1][x] in active
        assert chain[2][x] == ring[2][x]
    unused = [x for x in range(len(chain[1])) if x not in active]
    assert all(chain[2][x] != ring[2][x] for x in unused)
    assert [chain[1][x] for x in unused] == unused[:1] + unused[:-1]
    assert [ring[1][x] for x in unused] == unused[1:] + unused[:1]


if __name__ == "__main__":
    check()
