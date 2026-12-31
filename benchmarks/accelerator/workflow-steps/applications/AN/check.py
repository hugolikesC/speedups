"""Check clockwork cue tables and independent lamp energy accounting."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_shape(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(cue) is int and 0 <= cue < n for cue in nxt)
    assert all(type(j) is int and -20 <= j <= 20 and j % 5 == 0 for j in cost)
    if m:
        assert queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, ticks = pair
        assert type(start) is int and 0 <= start < n
        assert type(ticks) is int and horizon // 2 <= ticks <= horizon


def replay(nxt, cost, queries):
    # Accumulate absolute power in watts for each tenth of a second.
    # Convert to joules and deduct the reference wash once per request.
    answers = []
    for start, ticks in queries:
        state = start
        power_ticks = 0
        left = ticks
        while left:
            banks = 4 + cost[state] // 5
            power_ticks += 50 * banks
            state = nxt[state]
            left -= 1
        answers.append((state, power_ticks // 10 - 20 * ticks))
    return tuple(answers)


def hand_example():
    # Cue zero opens from blackout. One lap from cue one costs
    # -5 + 10 + 15 = 20 J, balancing the opening's -20 J.
    nxt = (1, 2, 3, 1, 3, 5)
    cost = (-20, -5, 10, 15, 20, 0)
    queries = ((0, 4), (4, 3), (2, 0), (3, 1), (2, 5), (5, 3), (4, 3))
    expected = ((1, 0), (2, 30), (2, 0), (1, 15), (1, 45), (5, 0), (2, 30))
    assert direct(nxt, cost, queries) == replay(nxt, cost, queries) == expected


def invariant(first, second):
    assert first[:2] == second[:2]
    assert tuple(q[0] for q in first[2]) == tuple(q[0] for q in second[2])


def main():
    hand_example()
    for seed in range(-6, 18):
        for n in (1, 2, 3, 8, 19, 55, 137, 269, 800):
            m = (7 * seed + 11 * n) % 23
            horizon = (seed + 3 * n) % 35
            data = generate(seed, n, m, horizon)
            check_shape(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            other = generate(seed, n, m, 0 if horizon else 1)
            check_shape(other, n, m, 0 if horizon else 1)
            invariant(data, other)
            actual = direct(*data)
            assert type(actual) is tuple and len(actual) == m
            for pair in actual:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(value) is int for value in pair)
            assert actual == replay(*data), (seed, n, m, horizon)

    # Inspect generated data only. No long rehearsal is replayed.
    n, m, horizon = 4096, 512, 10**15
    data = generate(239, n, m, horizon)
    check_shape(data, n, m, horizon)
    assert data == generate(239, n, m, horizon)
    invariant(data, generate(239, n, m, 17))
    nxt, cost, queries = data
    changed = generate(240, n, m, horizon)
    assert nxt != changed[0] and cost != changed[1]
    assert [p[0] for p in queries] != [p[0] for p in changed[2]]
    assert min(cost) < 0 < max(cost)
    assert len({q[0] for q in queries}) > 100
    assert len({q[1] for q in queries}) > 100
    arrivals = [0] * n
    for cue in nxt:
        arrivals[cue] += 1
    assert arrivals.count(0) > 1 and max(arrivals) > 1


if __name__ == "__main__":
    main()
