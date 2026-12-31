"""Verify the fixtures by composing jumps with exact signed costs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(job):
    assert type(job) is tuple and len(job) == 5
    label, nxt, cost, queries, expected = job
    assert type(label) is str and 1 <= len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert all(type(xs) is tuple for xs in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in cost)
    assert len(queries) == len(expected) <= 64
    for pairs in (queries, expected):
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int for v in pair)
            assert 0 <= pair[0] < n
    for (_, steps), (_, total) in zip(queries, expected):
        assert 0 <= steps <= 10**15 and abs(total) <= steps * 1_000_000


def composed(nxt, cost, queries):
    # Each round doubles the jump length without looking for a cycle.
    current = [s for s, _ in queries]
    totals = [0] * len(queries)
    bit = 1
    highest = max((k for _, k in queries), default=0)
    while bit <= highest:
        for i, (_, k) in enumerate(queries):
            if k & bit:
                totals[i] += cost[current[i]]
                current[i] = nxt[current[i]]
        bit *= 2
        if bit <= highest:
            cost = tuple(a + cost[j] for a, j in zip(cost, nxt))
            nxt = tuple(nxt[j] for j in nxt)
    return tuple(zip(current, totals))


def check():
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    names, requests = set(), set()
    long_totals = []
    for job in jobs:
        validate(job)
        label, nxt, cost, queries, expected = job
        assert label not in names and (nxt, cost, queries) not in requests
        names.add(label)
        requests.add((nxt, cost, queries))
        assert composed(nxt, cost, queries) == expected, label
        repeated = {}
        for (point, steps), answer in zip(queries, expected):
            assert repeated.setdefault((point, steps), answer) == answer
            if steps <= 32:
                total = 0
                for _ in range(steps):
                    total += cost[point]
                    point = nxt[point]
                assert (point, total) == answer, label
            if steps == 10**15:
                long_totals.append(answer[1])
    assert 0 in long_totals and min(long_totals) < 0 < max(long_totals)
    assert any(len(q) == 1 and q[0][1] == 1 for _, _, _, q, _ in jobs)
    assert any(len(set(q)) < len(q) for _, _, _, q, _ in jobs)
    print("Verified", len(jobs), "cases and", sum(len(q) for _, _, _, q, _ in jobs),
          "ordered answers")


if __name__ == "__main__":
    check()
