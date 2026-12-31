"""Check carousel generation and the order of holds and transitions."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(table) is tuple for table in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(y) is int and 0 <= y < n for y in nxt)
    assert all(type(ms) is int and 0 < ms <= 1000000 for ms in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        photo, steps = request
        assert type(photo) is int and 0 <= photo < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not queries or queries[0][1] == horizon
    return nxt, cost, tuple(photo for photo, _ in queries)


def replay(nxt, cost, queries):
    # Reconstruct each small itinerary first. Its last photo is the one
    # about to appear, so only the earlier entries contribute display time.
    answers = []
    for start, length in queries:
        path = [start]
        while len(path) <= length:
            path.append(nxt[path[-1]])
        answers.append((path[-1], sum(cost[photo] for photo in path[:-1])))
    return tuple(answers)


def check_answers(data):
    expected = replay(*data)
    actual = direct(*data)
    assert type(actual) is tuple and actual == expected
    for reply in actual:
        assert type(reply) is tuple and len(reply) == 2
        assert all(type(value) is int for value in reply)


def hand_worked():
    # 3 and 5 merge at 4, then enter the 1, 2, 0 reel. Starting from 3,
    # five completed holds take 3+7+6+5+4 seconds and leave photo 1 next.
    nxt = (1, 2, 0, 4, 1, 4, 6)
    cost = (4000, 6000, 5000, 3000, 7000, 2000, 8000)
    requests = ((3, 0), (3, 1), (3, 2), (5, 2), (3, 5), (5, 6),
                (6, 3), (0, 4), (5, 2))
    expected = ((3, 0), (4, 3000), (1, 10000), (1, 9000), (1, 25000),
                (2, 30000), (6, 24000), (1, 19000), (1, 9000))
    assert direct(nxt, cost, requests) == expected
    assert replay(nxt, cost, requests) == expected


def main():
    hand_worked()
    sizes = ((1, 4), (2, 1), (3, 9), (7, 3), (12, 8), (23, 7), (47, 12), (91, 15))
    for seed in (-71, 0, 1, 15, 451, 123456789):
        for n, m in sizes:
            empty = generate(seed, n, 0, 9)
            validate(empty, n, 0, 9)
            check_answers(empty)
            fixed = None
            for horizon in (0, 1, 2, 7, 16, 41):
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                assert data[:2] == empty[:2]
                routes = validate(data, n, m, horizon)
                if fixed is None:
                    fixed = routes
                assert routes == fixed
                check_answers(data)

    # Very large step counts are generated and inspected only.
    n, m = 1024, 257
    baseline = validate(generate(193, n, m, 1), n, m, 1)
    changed = validate(generate(194, n, m, 1), n, m, 1)
    assert all(a != b for a, b in zip(baseline, changed))
    nxt, costs, starts = baseline
    incoming = [0] * n
    for photo, successor in enumerate(nxt):
        assert successor <= photo + 1
        incoming[successor] += 1
    assert max(incoming) >= 3 and incoming.count(0) >= 2
    assert len(set(costs)) >= 4 and len(set(starts)) >= 16
    for horizon in (10**15 - 1, 10**15):
        data = generate(193, n, m, horizon)
        assert data == generate(193, n, m, horizon)
        assert validate(data, n, m, horizon) == baseline
        assert len({steps for _, steps in data[2]}) >= 16


if __name__ == "__main__":
    main()
