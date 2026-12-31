"""Check station generation and short forecasts using explicit visit lists."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(target <= i + 1 for i, target in enumerate(nxt))
    cuts = (0, 250, 400, 500, 600, 700, 800, 1000, 1250, 1500)
    areas = {width * length for width in (300, 375, 400, 450) for length in cuts}
    assert all(type(c) is int and c + 180000 in areas for c in cost)
    if queries:
        assert queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon


def compare_horizons(a, b):
    assert a[0] == b[0] and a[1] == b[1]
    assert tuple(q[0] for q in a[2]) == tuple(q[0] for q in b[2])


def by_visits(nxt, cost, queries):
    results = []
    for start, steps in queries:
        assert steps < 1000
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        results.append((path[-1], sum(cost[p] for p in path[:-1])))
    return tuple(results)


def check_answers(data):
    got = direct(*data)
    assert type(got) is tuple and len(got) == len(data[2])
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
    assert got == by_visits(*data)


def hand_worked():
    # With 300 mm paper the planned 600 mm cut equals the allowance.
    # The repeating cuts of 400, 800 and 1000 mm cost 120000 extra per lap.
    nxt = (1, 2, 0, 4, 1, 4)
    cost = (-60000, 60000, 120000, -180000, 0, 30000)
    queries = ((3, 6), (5, 4), (0, 3), (1, 5), (5, 4))
    # From 3, the two extra cartons contribute -180000 before reaching 1.
    # One lap adds 120000, then the next carton adds 60000 and leaves 2.
    expected = ((2, 0), (0, 210000), (0, 120000), (0, 300000), (0, 210000))
    assert direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ((4, 0), (0, 1))) == ((4, 0), (1, -60000))
    assert direct(nxt, cost, ()) == ()


def main():
    hand_worked()
    checked = 0
    for seed in (-31, 0, 1, 2, 7, 21, 91, 10583):
        for n in (1, 2, 9, 27, 61, 133, 257):
            for m, horizon in ((0, 8), (1, 0), (9, 1), (5, 4), (13, 23), (16, 151)):
                data = generate(seed, n, m, horizon)
                schema(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                alternate = generate(seed, n, m, 2 * horizon + 7)
                schema(alternate, n, m, 2 * horizon + 7)
                compare_horizons(data, alternate)
                check_answers(data)
                checked += 1

    # Only inspect generated records at the maximum horizon.
    a = generate(5, 1024, 100, 10**15)
    b = generate(6, 1024, 100, 10**15)
    for seed, data in ((5, a), (6, b)):
        schema(data, 1024, 100, 10**15)
        assert data == generate(seed, 1024, 100, 10**15)
        compare_horizons(data, generate(seed, 1024, 100, 0))
        prefix = generate(seed, 1024, 17, 10**15)
        assert prefix == (data[0], data[1], data[2][:17])
        nxt, cost, queries = data
        assert min(cost) < 0 < max(cost)
        assert len(set(nxt)) < len(nxt)
        assert sum(target <= index for index, target in enumerate(nxt)) > 1
        assert len(set(q[1] for q in queries)) > 1
    assert a[0] != b[0] and a[1] != b[1]
    assert tuple(q[0] for q in a[2]) != tuple(q[0] for q in b[2])
    print("Checked", checked, "small programs and two large-horizon generations.")


if __name__ == "__main__":
    main()
