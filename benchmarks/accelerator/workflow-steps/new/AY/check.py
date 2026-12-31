"""Validate room checklists and walk answers on synthetic inputs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert all(type(dest) is int and 0 <= dest < n for dest in nxt)
    assert all(type(seconds) is int and 0 < seconds <= 1000000 for seconds in cost)
    assert type(queries) is tuple and len(queries) == m
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        card, steps = q
        assert type(card) is int and 0 <= card < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon


def compare(data):
    nxt, cost, queries = data
    results = direct(*data)
    assert type(results) is tuple and len(results) == len(queries)
    for (card, count), answer in zip(queries, results):
        # Record the duration of each completed card, then add the list.
        completed = []
        while len(completed) < count:
            completed.append(cost[card])
            card = nxt[card]
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in answer)
        assert answer == (card, sum(completed))


def schedules(data):
    nxt, cost, queries = data
    return nxt, cost, tuple(card for card, _ in queries)


def hand_example():
    # Cards 3 and 4 take 70 seconds. Starting at card 2, the next three
    # tasks take 120, 85 and 50 seconds and return to card 2.
    nxt = (2, 0, 1, 4, 2, 4)
    cost = (50, 85, 120, 45, 25, 95)
    queries = ((3, 0), (3, 1), (3, 2), (3, 5), (5, 3), (1, 4), (3, 5))
    assert direct(nxt, cost, queries) == (
        (3, 0), (4, 45), (2, 70), (2, 325), (1, 240), (0, 340), (2, 325)
    )


def check():
    hand_example()
    for seed in (-79, 0, 1, 7, 888, 4071):
        for n in (1, 2, 3, 4, 5, 10, 18, 37, 64, 137, 241, 371):
            for m, horizon in ((0, 8), (1, 0), (6, 1), (11, 17), (23, 47)):
                data = generate(seed, n, m, horizon)
                validate(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                changed = generate(seed, n, m, horizon + 13)
                validate(changed, n, m, horizon + 13)
                assert schedules(changed) == schedules(data)
                compare(data)

    # Large horizons are generation checks only.
    a = generate(202, 1500, 240, 10**15)
    b = generate(203, 1500, 240, 10**15)
    for data in (a, b):
        validate(data, 1500, 240, 10**15)
        nxt, cost, queries = data
        assert len(set(nxt)) < len(nxt)
        assert len(set(cost)) > 10
        assert len({steps for _, steps in queries}) > 1
        assert len({card for card, _ in queries}) > 1
    assert a == generate(202, 1500, 240, 10**15)
    assert schedules(a) == schedules(generate(202, 1500, 240, 0))
    assert all(x != y for x, y in zip(schedules(a), schedules(b)))


if __name__ == "__main__":
    check()
