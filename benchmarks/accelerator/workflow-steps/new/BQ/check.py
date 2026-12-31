"""Literal itinerary replay, schema checks and independent map examples."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(job, n, m, horizon):
    assert type(job) is tuple and len(job) == 3
    assert all(type(part) is tuple for part in job)
    nxt, cost, queries = job
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 45 <= x <= 600 and x % 5 == 0 for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return tuple(start for start, _ in queries)


def replay(nxt, cost, queries):
    guide = tuple(zip(nxt, cost))
    answers = []
    for point, remaining in queries:
        assert remaining <= 100
        legs = []
        while remaining:
            point, length = guide[point]
            legs.append(length)
            remaining -= 1
        answers.append((point, sum(legs)))
    return tuple(answers)


def compare(job):
    result = direct(*job)
    assert type(result) is tuple and len(result) == len(job[2])
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair)
    assert result == replay(*job)
    return result


def hand_example():
    # Pages 0 and 2 lead out, 3 and 1 return. Two approaches join at 5.
    # From page 4 the first three legs cover 75 + 200 + 175 metres.
    nxt = (2, 0, 3, 1, 5, 3, 5)
    cost = (120, 120, 175, 175, 75, 200, 95)
    queries = ((4, 0), (0, 4), (4, 3), (6, 2), (5, 4), (2, 3), (4, 3))
    expected = ((4, 0), (0, 590), (1, 450), (3, 295), (2, 615), (0, 470), (1, 450))
    assert compare((nxt, cost, queries)) == expected


def small_checks():
    sizes = (1, 2, 3, 4, 5, 8, 13, 23, 37, 64, 91, 121, 189, 254)
    lengths = (0, 1, 2, 3, 7, 10, 19, 36, 63, 100)
    trials = 0
    for i, seed in enumerate((*range(-7, 8), 2**103 + 11)):
        for j, n in enumerate(sizes):
            m = (i * 11 + j * 3) % 27
            horizon = lengths[(i + j) % len(lengths)]
            job = generate(seed, n, m, horizon)
            origins = validate(job, n, m, horizon)
            assert job == generate(seed, n, m, horizon)
            compare(job)
            other = 0 if horizon else 95
            again = generate(seed, n, m, other)
            assert validate(again, n, m, other) == origins
            assert again[:2] == job[:2]
            trials += 1
    assert trials >= 180


def diversity():
    job = generate(835, 481, 144, 77)
    starts = validate(job, 481, 144, 77)
    compare(job)
    nxt, cost, queries = job
    assert len(set(nxt)) < len(nxt)
    assert len(set(cost)) > 20 and len(set(starts)) > 20
    assert len({steps for _, steps in queries}) > 10
    assert generate(836, 481, 144, 77)[:2] != job[:2]
    compare((nxt, cost, tuple((i, 1) for i in range(len(nxt)))))


def generation_only():
    seed, n, m = -185, 711, 251
    small = generate(seed, n, m, 2)
    huge = generate(seed, n, m, 10**15)
    assert validate(huge, n, m, 10**15) == validate(small, n, m, 2)
    assert huge[:2] == small[:2]
    assert huge == generate(seed, n, m, 10**15)
    validate(generate(0, 1, 0, 10**15), 1, 0, 10**15)


if __name__ == "__main__":
    hand_example()
    small_checks()
    diversity()
    generation_only()
