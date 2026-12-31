"""Check route structure, horizon independence and departure accounting."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(job, n, m, horizon):
    assert type(job) is tuple and len(job) == 3
    nxt, cost, queries = job
    assert all(type(part) is tuple for part in job)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -15 <= c <= 49 for c in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        origin, steps = query
        assert type(origin) is int and 0 <= origin < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon


def by_path(nxt, cost, queries):
    results = []
    for origin, count in queries:
        assert count <= 100
        path = [origin]
        while len(path) <= count:
            path.append(nxt[path[-1]])
        finish = path.pop()
        results.append((finish, sum(cost[point] for point in path)))
    return tuple(results)


def compare(job):
    answers = direct(*job)
    assert type(answers) is tuple and len(answers) == len(job[2])
    assert all(type(pair) is tuple and len(pair) == 2 and
               all(type(x) is int for x in pair) for pair in answers)
    assert answers == by_path(*job)
    return answers


def hand_example():
    # Launches 4 and 5 merge at 3 and join the circuit at 2.
    # From 4, the first four departures give 9 - 7 + 3 + 30 = 35.
    nxt = (1, 2, 0, 2, 3, 3)
    cost = (30, -5, 3, -7, 9, 12)
    queries = ((4, 0), (4, 1), (4, 2), (5, 3), (4, 4), (0, 3),
               (2, 4), (3, 1), (5, 3))
    assert compare((nxt, cost, queries)) == (
        (4, 0), (3, 9), (2, 2), (0, 8), (1, 35), (0, 28),
        (0, 31), (2, -7), (0, 8))


def routes():
    nxt, cost, queries = generate(-43, 521, 240, 91)
    schema((nxt, cost, queries), 521, 240, 91)
    seen = set()
    circuits = 0
    for i in range(len(nxt)):
        here = set()
        while i not in seen and i not in here:
            here.add(i)
            i = nxt[i]
        if i in here:
            circuits += 1
        seen.update(here)
    assert circuits > 1 and len(set(nxt)) < len(nxt)
    assert min(cost) < 0 < max(cost)
    assert len({q[0] for q in queries}) > 20
    assert len({q[1] for q in queries}) > 20
    compare((nxt, cost, queries))


def check():
    hand_example()
    routes()
    sizes = (1, 2, 3, 4, 7, 11, 17, 35, 48, 67, 117, 143, 161, 245)
    horizons = (0, 1, 2, 3, 8, 17, 34, 55, 99)
    seed_values = (*range(-7, 8), 2**113 + 9)
    checked = 0
    for i, seed in enumerate(seed_values):
        for j, n in enumerate(sizes):
            m = (7 * i + 3 * j) % 23
            h = horizons[(i + j) % len(horizons)]
            job = generate(seed, n, m, h)
            schema(job, n, m, h)
            assert generate(seed, n, m, h) == job
            compare(job)
            other_h = 0 if h else 67
            other = generate(seed, n, m, other_h)
            schema(other, n, m, other_h)
            assert job[:2] == other[:2]
            assert tuple(q[0] for q in job[2]) == tuple(q[0] for q in other[2])
            checked += 1
    assert checked >= 180
    assert generate(23, 120, 30, 50)[:2] != generate(24, 120, 30, 50)[:2]
    short = generate(721, 751, 121, 1)
    huge = generate(721, 751, 121, 10**15)
    schema(huge, 751, 121, 10**15)
    assert huge[:2] == short[:2]
    assert all(a[0] == b[0] for a, b in zip(huge[2], short[2]))
    print("Small generated cases", checked)
    print("Hand example, route diversity and horizon invariance passed")


if __name__ == "__main__":
    check()
