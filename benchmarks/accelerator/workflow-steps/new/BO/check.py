"""Validate generated boards, deterministic scenarios and literal scores."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(table) is tuple for table in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(dest) is int and 0 <= dest < n for dest in nxt)
    assert all(type(tokens) is int and -5 <= tokens <= 12 for tokens in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, turns = query
        assert type(start) is int and 0 <= start < n
        assert type(turns) is int and horizon // 2 <= turns <= horizon
    if m:
        assert queries[0][1] == horizon
    assert data == generate(seed, n, m, horizon)
    return data


def replay(nxt, cost, queries):
    answers = []
    for start, turns in queries:
        assert turns <= 64
        visited = []
        position = start
        while len(visited) < turns:
            visited.append(position)
            position = nxt[position]
        answers.append((position, sum(cost[index] for index in visited)))
    return tuple(answers)


def check_play(data):
    got = direct(*data)
    assert type(got) is tuple and got == replay(*data)
    for answer in got:
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is int and type(answer[1]) is int


def hand_worked():
    # Four squares, cards 1 and 2, five tokens per lap. Landing on square 1
    # moves to square 3 and costs one token. Squares 2 and 3 pay -1 and 3.
    # From state 0 the first two moves are 0 -> 7 -> 3, earning 2 then 7.
    nxt = (7, 6, 7, 4, 2, 3, 0, 3)
    cost = (2, -1, 3, 5, -1, 3, 5, 7)
    queries = ((0, 0), (0, 1), (0, 2), (0, 5), (1, 1), (1, 3), (4, 2), (7, 4), (0, 2))
    expected = ((0, 0), (7, 2), (3, 9), (7, 16), (6, -1), (7, 6), (7, 2), (7, 14), (3, 9))
    assert direct(nxt, cost, queries) == expected
    assert replay(nxt, cost, queries) == expected


def fixed_inputs(data):
    nxt, cost, queries = data
    return nxt, cost, tuple(start for start, _ in queries)


def main():
    hand_worked()
    sizes = ((1, 5), (2, 1), (4, 7), (9, 12), (17, 4), (23, 8),
             (24, 14), (25, 15), (49, 11), (82, 13), (133, 20))
    for seed in (-81, 0, 1, 17, 97):
        for n, m in sizes:
            empty = validate(seed, n, 0, 9)
            check_play(empty)
            fixed = None
            for horizon in (0, 1, 2, 9, 31):
                data = validate(seed, n, m, horizon)
                assert data[:2] == empty[:2]
                if fixed is None:
                    fixed = fixed_inputs(data)
                assert fixed_inputs(data) == fixed
                check_play(data)

        # With 24 states there is one 12-square, two-card board. Moves
        # alternate card phases and paired starts represent the same square.
        nxt, _, queries = validate(seed, 24, 12, 29)
        assert all((i < 12) != (dest < 12) for i, dest in enumerate(nxt))
        for (a, x), (b, y) in zip(queries[::2], queries[1::2]):
            assert abs(a - b) == 12 and x == y

    # Inspect only generated inputs at large horizons.
    baseline = fixed_inputs(validate(203, 1453, 331, 0))
    alternate = fixed_inputs(validate(204, 1453, 331, 0))
    assert all(a != b for a, b in zip(baseline, alternate))
    nxt, cost, starts = baseline
    assert len(set(nxt)) < len(nxt) and min(cost) < 0 < max(cost)
    assert len(set(starts)) > 32
    for horizon in (10**15 - 1, 10**15):
        data = validate(203, 1453, 331, horizon)
        assert fixed_inputs(data) == baseline
        assert len({steps for _, steps in data[2]}) > 8


if __name__ == "__main__":
    main()
