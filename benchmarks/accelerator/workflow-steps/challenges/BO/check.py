"""Verify all replies with signed cost vectors for successive powers of two."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def doubled(nxt, cost, queries):
    # At each pass, both tables describe exactly span steps. Apply that
    # block where requested, then compose it with itself for the next pass.
    positions = [start for start, _ in queries]
    balances = [0] * len(queries)
    longest = max((steps for _, steps in queries), default=0)
    span = 1
    while span <= longest:
        for i, (_, steps) in enumerate(queries):
            if steps & span:
                at = positions[i]
                balances[i] += cost[at]
                positions[i] = nxt[at]
        span *= 2
        if span <= longest:
            cost = tuple(a + cost[b] for a, b in zip(cost, nxt))
            nxt = tuple(nxt[b] for b in nxt)
    return tuple(zip(positions, balances))


def depths(nxt):
    # Remove acyclic states from the outside in. Remaining cycles have
    # depth zero. Restore each branch after the depth of its parent is known.
    incoming = [0] * len(nxt)
    for y in nxt:
        incoming[y] += 1
    removed = [v for v, count in enumerate(incoming) if not count]
    i = 0
    while i < len(removed):
        y = nxt[removed[i]]
        incoming[y] -= 1
        if not incoming[y]:
            removed.append(y)
        i += 1
    depth = [0] * len(nxt)
    for v in reversed(removed):
        depth[v] = 1 + depth[nxt[v]]
    return depth


def verify(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 0 < len(label) <= 48
    assert all(type(seq) is tuple for seq in (nxt, cost, queries, expected))
    assert 1 <= len(nxt) == len(cost) <= 6000
    assert len(queries) == len(expected) <= 64
    assert all(type(x) is int and 0 <= x < len(nxt) for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for seq in (queries, expected):
        for pair in seq:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(value) is int for value in pair)
            assert 0 <= pair[0] < len(nxt)
    assert all(0 <= k <= 10**15 for _, k in queries)
    depth = depths(nxt)
    starts = {s for s, _ in queries if depth[s] > 0}
    assert len({depth[s] for s in starts}) < len(starts), label

    replies = doubled(nxt, cost, queries)
    assert len(replies) == len(expected)
    by_query = {}
    for request, actual, answer in zip(queries, replies, expected):
        assert actual == answer, (label, request, actual, answer)
        assert by_query.setdefault(request, answer) == answer
        start, steps = request
        assert abs(answer[1]) <= steps * 1000000
        if steps <= 64:
            state, total = start, 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            assert (state, total) == answer, (label, request)

    # Compare adjacent horizons even when the queries are interleaved.
    for (start, k), (at, total) in by_query.items():
        after = by_query.get((start, k + 1))
        if after is not None:
            assert after == (nxt[at], total + cost[at])
    return max(depth)


def main():
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    assert len({case[0] for case in suite}) == 8
    assert len({case[1:4] for case in suite}) == 8
    maximum_depths = [verify(case) for case in suite]
    assert max(maximum_depths) > 2800
    assert min(sum(k for _, k in case[3]) for case in suite) <= 6
    assert any(k == 10**15 for case in suite for _, k in case[3])
    assert any(len(set(case[3])) < len(case[3]) for case in suite)
    totals = [total for case in suite for _, total in case[4]]
    assert min(totals) < -(1 << 63) and max(totals) >= 1 << 63


if __name__ == "__main__":
    main()
