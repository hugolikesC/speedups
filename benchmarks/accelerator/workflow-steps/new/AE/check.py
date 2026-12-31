"""Check schedule generation, route structure and small cue replays."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(part) is tuple for part in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -15 <= x <= 30 for x in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, count = pair
        assert type(start) is type(count) is int
        assert 0 <= start < n and horizon // 2 <= count <= horizon
    assert m == 0 or queries[0][1] == horizon


def check_aisles(nxt, cost):
    # Introductory cases alone receive at least 50 seconds. Recover each
    # gallery and check its arrows independently in physical tour order.
    doors = [i for i, delta in enumerate(cost) if delta >= 20]
    assert doors[0] == 0
    for first, end in zip(doors, doors[1:] + [len(nxt)]):
        size = end - first
        def rank(case):
            offset = case - first
            return size - 1 - offset // 2 if offset % 2 else offset // 2

        for case in range(first, end):
            dest = nxt[case]
            assert first <= dest < end
            advance = size if dest == first else rank(dest)
            assert 1 <= advance - rank(case) <= 6

        # At least the first four cases, or the entire smaller gallery,
        # must belong to the standard circuit.
        regular = {first}
        x = nxt[first]
        while x != first:
            assert x not in regular
            regular.add(x)
            x = nxt[x]
        assert len(regular) >= min(size, 4)
        for case in range(first, end):
            if case not in regular:
                assert rank(nxt[case]) == (rank(case) + 1) % size


def replay(nxt, cost, start, count):
    # Account in actual seconds, subtracting the budget only at the end.
    elapsed = 0
    x = start
    remaining = count
    while remaining:
        elapsed += 30 + cost[x]
        x = nxt[x]
        remaining -= 1
    return x, elapsed - 30 * count


def check():
    # Preview 3, 1, 0, 2 lasts 45 + 24 + 50 + 30 seconds, so case 4
    # is next and the controller is 29 seconds late.
    hand = ((2, 0, 4, 1, 5, 0), (20, -6, 0, 15, -10, 2),
            ((3, 4), (0, 4), (3, 2), (4, 1), (1, 0), (3, 4)))
    check_aisles(*hand[:2])
    assert direct(*hand) == ((4, 29), (0, 12), (0, 9), (5, -10), (1, 0), (4, 29))

    sizes = (1, 2, 3, 4, 5, 9, 10, 17, 18, 27, 59, 74, 75, 83, 104, 189)
    for i in range(240):
        n, m, horizon = sizes[i % len(sizes)], (7 * i) % 29, (11 * i) % 67
        seed = i * 701 - 4000
        data = generate(seed, n, m, horizon)
        assert data == generate(seed, n, m, horizon)
        schema(data, n, m, horizon)
        nxt, cost, queries = data
        check_aisles(nxt, cost)
        long_data = generate(seed, n, m, 10**15)
        schema(long_data, n, m, 10**15)
        assert long_data[:2] == data[:2]
        assert tuple(x for x, _ in long_data[2]) == tuple(x for x, _ in queries)
        actual = direct(*data)
        assert type(actual) is tuple and len(actual) == m
        for pair, query in zip(actual, queries):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int
            assert pair == replay(nxt, cost, *query)

    a, b = (generate(seed, 1200, 320, 10**15) for seed in (1, 2))
    assert all(x != y for x, y in zip(a, b))
    for data in (a, b):
        schema(data, 1200, 320, 10**15)
        check_aisles(*data[:2])
        assert min(data[1]) < 0 < max(data[1])
        assert len({start for start, _ in data[2]}) > 1
        assert len({steps for _, steps in data[2]}) > 1
    print("Passed hand replay, 240 small batches and large-horizon checks.")


if __name__ == "__main__":
    check()
