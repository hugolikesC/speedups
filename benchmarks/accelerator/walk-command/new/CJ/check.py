"""Check the espresso service plans without replaying long forecasts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    links, costs, requests = data
    assert all(type(column) is tuple for column in data)
    assert len(links) == len(costs) == n
    assert len(requests) == m
    assert all(type(v) is int and 0 <= v < n for v in links)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in costs)
    assert all(v % 500 == 0 for v in costs)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        launch, drinks = request
        assert type(launch) is int and 0 <= launch < n
        assert type(drinks) is int and horizon // 2 <= drinks <= horizon
    assert not requests or requests[0][1] == horizon


def reference(links, costs, requests):
    # Play all active counters in lockstep, leaving completed orders alone.
    positions = [start for start, _ in requests]
    totals = [0] * len(requests)
    for round_no in range(max((steps for _, steps in requests), default=0)):
        for i, (_, steps) in enumerate(requests):
            if steps > round_no:
                old = positions[i]
                positions[i] = links[old]
                totals[i] += costs[old]
    return tuple(zip(positions, totals))


def consistent(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    validate(data, n, m, horizon)
    assert data == generate(seed, n, m, horizon)
    other_horizon = 0 if horizon else 57
    other = generate(seed, n, m, other_horizon)
    validate(other, n, m, other_horizon)
    assert data[:2] == other[:2]
    assert all(a[0] == b[0] for a, b in zip(data[2], other[2]))
    return data


def check_small():
    cases = 0
    for seed in (-12, 0, 4, 39, 2**61 + 15):
        for n in (1, 2, 3, 9, 24, 63, 134, 373):
            for horizon in (0, 1, 3, 9, 47, 181):
                data = consistent(seed, n, (cases * 11 + 3) % 17, horizon)
                answer = direct(*data)
                assert type(answer) is tuple and len(answer) == len(data[2])
                for pair in answer:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(value) is int for value in pair)
                assert answer == reference(*data)
                cases += 1
    assert cases == 240
    a = generate(18, 733, 35, 11)
    b = generate(19, 733, 35, 11)
    assert all(left != right for left, right in zip(a, b))
    assert min(a[1]) < 0 < max(a[1])
    assert len(set(a[0])) < len(a[0])


def check_example():
    # Six offers 12 seconds apart with a 50 second service target.
    # The three drinks starting at 3, 2 and 5 take 144 seconds combined.
    # Returning to 3 therefore saves six seconds per complete rotation.
    links = (3, 0, 5, 2, 2, 3)
    costs = (-14000, 10000, -14000, 10000, -2000, -2000)
    requests = ((0, 0), (0, 1), (0, 4), (1, 5), (4, 2), (2, 6), (5, 1), (0, 4))
    expected = (
        (0, 0), (3, -14000), (3, -20000), (3, -10000),
        (5, -16000), (2, -12000), (3, -2000), (3, -20000),
    )
    assert direct(links, costs, requests) == expected
    assert direct(links, costs, ()) == ()


if __name__ == "__main__":
    check_example()
    check_small()
    for n, m in ((1, 9), (17, 0), (815, 54)):
        consistent(913, n, m, 10**15)
