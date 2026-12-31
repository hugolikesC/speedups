"""Small literal playback checks and generation-only checks for long previews."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple
    assert len(nxt) == len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in cost)
    assert min(cost) >= -40000  # Rendering demand must be nonnegative.
    assert type(queries) is tuple and len(queries) == m
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    if m > 1:
        assert queries[1] == (queries[0][0], horizon // 2)
    if n >= 8:
        assert min(cost) < 0 < max(cost)
    if 8 <= n <= 75:
        # One complete clip. Both title endings point to the reveal.
        title_end, = [i for i, x in enumerate(nxt) if x > i + 1]
        reveal = nxt[title_end]
        assert nxt[reveal - 1] == reveal
        assert reveal < nxt[n - 2] < n - 2
        assert nxt[n - 1] == n - 1


def trace(nxt, cost, queries):
    # Recover every visited frame first. Charge all but the final state.
    answers = []
    for start, length in queries:
        path = [start]
        while len(path) <= length:
            path.append(nxt[path[-1]])
        answers.append((path[-1], sum(cost[x] for x in path[:-1])))
    return tuple(answers)


def check_answers(data):
    actual = direct(*data)
    assert type(actual) is tuple
    for result in actual:
        assert type(result) is tuple and len(result) == 2
        assert all(type(x) is int for x in result)
    assert actual == trace(*data)
    nxt, cost, _ = data
    if 8 <= len(nxt) <= 75:
        alternate = next(i + 1 for i, x in enumerate(nxt) if x > i + 1)
        reveal = nxt[alternate - 1]
        titles = ((0, alternate), (alternate, reveal - alternate))
        assert direct(nxt, cost, titles) == (
            (reveal, sum(cost[:alternate])),
            (reveal, sum(cost[alternate:reveal])),
        )


def fixed_starts(a, b):
    assert a[:2] == b[:2]
    assert tuple(x for x, _ in a[2]) == tuple(x for x, _ in b[2])


def hand_case():
    # Titles 0 and 1 share reveal 2. Frames 3 and 4 cost -2000 per
    # complete pass. Frame 5 is an independent, stationary poster.
    nxt = (2, 2, 3, 4, 3, 5)
    cost = (8000, 4000, 2000, -3000, 1000, -20000)
    requests = ((0, 0), (0, 1), (0, 2), (1, 3), (2, 5), (0, 6), (5, 4), (0, 1), (4, 3))
    expected = ((0, 0), (2, 8000), (3, 10000), (4, 3000), (3, -2000),
                (3, 6000), (5, -80000), (2, 8000), (3, -1000))
    assert direct(nxt, cost, requests) == expected
    assert trace(nxt, cost, requests) == expected


def main():
    hand_case()
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 17, 29, 50, 74, 75, 76, 133, 317)
    requests = (0, 1, 2, 3, 8, 11, 15, 22, 25, 31)
    lengths = (0, 1, 2, 5, 7, 11, 18, 29, 43, 64, 79)
    seeds = (-2**44, -191, -2, -1, 0, 1, 3, 5, 9, 14, 28, 37, 107, 520, 2**42 + 3)
    for i, seed in enumerate(seeds):
        for j, n in enumerate(sizes):
            m = requests[(i + j) % len(requests)]
            horizon = lengths[(3 * i + j) % len(lengths)]
            data = generate(seed, n, m, horizon)
            check_schema(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            other = generate(seed, n, m, 0 if horizon else 19)
            fixed_starts(data, other)
            check_answers(data)

    a = generate(1, 120, 48, 27)
    b = generate(2, 120, 48, 27)
    assert all(x != y for x, y in zip(a, b))

    # Never send these long requests to either literal evaluator.
    for n, m in ((1, 0), (1, 3), (5107, 257)):
        data = generate(709, n, m, 10**15)
        check_schema(data, n, m, 10**15)
        fixed_starts(data, generate(709, n, m, 1))
        if n > 1:
            nxt, cost, queries = data
            assert sum(x == i for i, x in enumerate(nxt)) >= 2
            assert len(set(queries)) < m
            assert len(set(x for x, _ in queries)) > 10
            assert len(set(k for _, k in queries)) > 10


if __name__ == "__main__":
    main()
