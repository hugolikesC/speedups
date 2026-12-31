"""Verify the generated schedules and compare individual cue traces."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def replay(nxt, cost, queries):
    answers = []
    for start, length in queries:
        current = start
        charges = []
        while len(charges) < length:
            charges.append(cost[current])
            current = nxt[current]
        answers.append((current, sum(charges)))
    return tuple(answers)


def schema(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    assert type(data) is tuple and len(data) == 3
    assert data == generate(seed, n, m, horizon)
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    assert not queries or queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        x, steps = pair
        assert type(x) is int and 0 <= x < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    other_nxt, other_cost, other = generate(seed, n, m, 0 if horizon else 101)
    assert nxt == other_nxt and cost == other_cost
    assert tuple(p[0] for p in queries) == tuple(p[0] for p in other)
    return data


def small(seed, n, m, horizon):
    data = schema(seed, n, m, horizon)
    answers = direct(*data)
    assert type(answers) is tuple and len(answers) == m
    for pair in answers:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
    assert answers == replay(*data), (seed, n, m, horizon)


def hand_example():
    # The show saves 42 + 19 - 13 = 48 crew-seconds per performance.
    # Starts 4 and 5 both reach cue 1 after two steps, with 12 and -11.
    nxt = (1, 2, 0, 1, 3, 3, 6)
    cost = (42, 19, -13, -8, 20, -3, -5)
    queries = ((0, 3), (2, 0), (4, 2), (5, 2), (4, 5), (4, 2), (6, 4))
    expected = ((0, 48), (2, 0), (1, 12), (1, -11), (1, 60), (1, 12), (6, -20))
    assert replay(nxt, cost, queries) == direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ()) == ()


def main():
    hand_example()
    for seed in (-271, 0, 1, 6, 89, 1203):
        for n in (1, 2, 5, 9, 18, 47, 136):
            for horizon in (0, 1, 4, 17, 42, 61):
                m = (0, 1, 8, 17, 27, 41)[(seed + n + horizon) % 6]
                small(seed, n, m, horizon)

    # Large horizons are used only for generation and structural checks.
    schema(-31, 1, 1, 10**15)
    schema(72, 17, 0, 10**15 - 1)
    nxt, cost, queries = schema(291, 593, 90, 10**15)
    assert min(cost) < 0 < max(cost)
    assert len({q[0] for q in queries}) > 1 and len({q[1] for q in queries}) > 1
    incoming = [0] * len(nxt)
    for target in nxt:
        incoming[target] += 1
    assert min(incoming) == 0 and max(incoming) >= 3
    other = generate(292, 593, 90, 10**15)
    assert nxt != other[0] and cost != other[1] and queries != other[2]


if __name__ == "__main__":
    main()
