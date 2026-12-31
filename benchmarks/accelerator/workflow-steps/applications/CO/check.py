"""Check route structure, request invariants and travel-time accounting."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_job(job, n, m, horizon):
    assert type(job) is tuple and len(job) == 3
    nxt, cost, queries = job
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 and 500 + v > 0 for v in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        start, steps = request
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon
    if queries:
        assert queries[0][1] == horizon


def reference(nxt, cost, queries):
    # Sum actual segment durations, then compare the arrival to the timetable.
    edges = tuple(zip(nxt, (500 + delta for delta in cost)))
    out = []
    for start, count in queries:
        assert count <= 100
        position = start
        arrival = 0
        remaining = count
        while remaining:
            position, duration = edges[position]
            arrival += duration
            remaining -= 1
        out.append((position, arrival - count * 500))
    return tuple(out)


def check_answers(job):
    results = direct(*job)
    assert type(results) is tuple and len(results) == len(job[2])
    for pair in results:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
    assert results == reference(*job)


def fixed_route():
    # Starting at 4 adds -55 and 125 before joining at 2. Each further
    # circuit through 2, 0 and 1 contributes -15 - 20 + 30 = -5 ms.
    job = ((1, 2, 0, 2, 3), (-20, 30, -15, 125, -55),
           ((4, 0), (4, 2), (4, 5), (1, 3), (2, 4), (4, 5)))
    expected = ((4, 0), (2, 70), (2, 65), (1, -5), (0, -20), (2, 65))
    assert direct(*job) == expected == reference(*job)


def invariant(first, second):
    assert first[:2] == second[:2]
    assert tuple(q[0] for q in first[2]) == tuple(q[0] for q in second[2])


def main():
    fixed_route()
    checked = 0
    for seed in (-42, 0, 1, 18, 998, 123456789):
        for n in (1, 2, 9, 31, 96, 375, 721):
            for m in (0, 1, 17):
                baseline = generate(seed, n, m, 0)
                for horizon in (0, 1, 9, 60):
                    job = generate(seed, n, m, horizon)
                    check_job(job, n, m, horizon)
                    assert job == generate(seed, n, m, horizon)
                    invariant(baseline, job)
                    check_answers(job)
                    checked += 1

    # Large horizons are generated only. Keep the direct walk bounded.
    for seed in (7, 72):
        baseline = generate(seed, 2048, 513, 1)
        job = generate(seed, 2048, 513, 10**15)
        check_job(job, 2048, 513, 10**15)
        invariant(baseline, job)
        assert job == generate(seed, 2048, 513, 10**15)
        nxt, cost, queries = job
        assert len(set(nxt)) < len(nxt) and min(cost) < 0 < max(cost)
        assert len(set(queries)) > 1 and len({s for s, _ in queries}) > 1
    first = generate(37, 127, 20, 8)
    second = generate(38, 127, 20, 8)
    assert all(a != b for a, b in zip(first, second))
    print("Verified", checked, "small jobs, a hand-worked route and two long-horizon inputs.")


if __name__ == "__main__":
    main()
