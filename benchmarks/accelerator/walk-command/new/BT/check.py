"""Small structural checks and independent trips for the mooring schedule."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _routes, direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in cost)
    assert len(queries) == m
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(pair[0] for pair in queries)


def replay(nxt, cost, queries):
    answers = []
    for start, count in queries:
        path = [start]
        while len(path) <= count:
            path.append(nxt[path[-1]])
        answers.append((path[-1], sum(cost[departure] for departure in path[:-1])))
    return tuple(answers)


def check_answers(data):
    answers = direct(*data)
    assert type(answers) is tuple
    for pair in answers:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair)
    assert answers == replay(*data)


def check_sheet():
    # Job zero ends exactly when job two starts. Job one misses it.
    sheet = [
        (0, 540, 720),
        (360, 540, 420),
        (720, 540, 450),
        (1140, 540, 360),
        (1500, 540, 630),
    ]
    links, differences = _routes(sheet)
    assert links == [2, 3, 4, 4, 0]
    assert differences == [180, -120, -90, -180, 90]
    # From one, the four jobs are 1, 3, 4 and 0. Their sum is -30.
    queries = ((1, 4), (4, 0), (0, 3), (3, 2), (2, 6), (1, 4))
    data = tuple(links), tuple(differences), queries
    assert direct(*data) == ((2, -30), (4, 0), (0, 180), (0, -90), (2, 360), (2, -30))
    check_answers(data)

    # Independently search the booking list in chronological order.
    for gap in (120, 300, 720, 1080):
        board = [(i * gap, 900, 360 + (i * 151) % 900) for i in range(24)]
        links, differences = _routes(board)
        for i, (start, budget, duration) in enumerate(board):
            ready = start + duration
            reachable = [j for j, job in enumerate(board) if job[0] >= ready]
            assert links[i] == (reachable[0] if reachable else 0)
            assert differences[i] == duration - budget


def main():
    check_sheet()
    for seed in (-(1 << 66) + 31, -1, 0, 2, 37, 803):
        for n in (1, 2, 7, 16, 37, 75, 149, 460):
            m = 7 + (seed + n) % 13
            fixed = None
            for horizon in (0, 1, 2, 13, 72, 10**15):
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                signature = validate(data, n, m, horizon)
                if fixed is None:
                    fixed = signature
                assert signature == fixed
                if horizon < 10**15:
                    check_answers(data)
            empty = generate(seed, n, 0, 21)
            assert validate(empty, n, 0, 21)[:2] == fixed[:2]
            check_answers(empty)

    a = validate(generate(5, 460, 30, 31), 460, 30, 31)
    b = validate(generate(6, 460, 30, 31), 460, 30, 31)
    assert all(part_a != part_b for part_a, part_b in zip(a, b))
    nxt, cost, _ = a
    assert min(cost) < 0 < max(cost)
    assert len(set(nxt)) < len(nxt)
    assert len({x for i, x in enumerate(nxt) if x <= i}) > 1


if __name__ == "__main__":
    main()
