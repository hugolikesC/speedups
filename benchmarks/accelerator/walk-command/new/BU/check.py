"""Independent checks for dispatch forecasts on a fixed freight board."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def verify_inputs(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    links, expenses, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(links) == len(expenses) == n
    assert len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in links)
    # At most seven 95 km gaps and two offsets of 30 km. The largest
    # dock charge is 35 minutes of staging plus an 1850 cent fee.
    upper = 145 * (7 * 95 + 60) + 35 * 60 + 1850 - 5000
    assert all(type(c) is int and -4700 <= c <= upper for c in expenses)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, length = query
        assert type(start) is int and 0 <= start < n
        assert type(length) is int and horizon // 2 <= length <= horizon
    if queries:
        assert queries[0][1] == horizon


def reference(links, expenses, queries):
    ledger = tuple(zip(links, expenses))
    result = []
    for current, remaining in queries:
        charges = []
        while remaining:
            current, fee = ledger[current]
            charges.append(fee)
            remaining -= 1
        result.append((current, sum(charges)))
    return tuple(result)


def hand_example():
    # At 145 cents per km and 60 per minute, 8 km and 20 minutes cost
    # 2360 cents. The 5000 cent allowance makes this a 2640 cent saving.
    # Lanes 0 and 1 alternate for a net saving of 200 cents per turn.
    # From 3 the first three transfers cost 4000 - 1500 + 2440 = 4940.
    links = (1, 0, 1, 2)
    expenses = (-2640, 2440, -1500, 4000)
    queries = ((3, 0), (3, 1), (3, 2), (3, 3), (0, 2), (1, 5), (2, 4), (3, 3))
    expected = ((3, 0), (2, 4000), (1, 2500), (0, 4940),
                (0, -200), (0, 2040), (0, 740), (0, 4940))
    assert direct(links, expenses, queries) == expected
    assert reference(links, expenses, queries) == expected
    assert direct((0,), (-270,), ((0, 4), (0, 0))) == ((0, -1080), (0, 0))
    assert direct((0,), (600,), ()) == ()


def check_small():
    sizes = (1, 2, 3, 5, 8, 9, 15, 24, 37, 63, 109, 207)
    horizons = (0, 1, 2, 4, 9, 22, 53, 108, 231)
    for i, n in enumerate(sizes):
        for k in range(20):
            seed = 157 * (k - 7)
            m = (k + 3 * i) % 20
            h = horizons[(2 * k + i) % len(horizons)]
            args = generate(seed, n, m, h)
            verify_inputs(args, n, m, h)
            assert args == generate(seed, n, m, h)
            alternate = generate(seed, n, m, 3 * h + 1)
            verify_inputs(alternate, n, m, 3 * h + 1)
            assert alternate[:2] == args[:2]
            assert tuple(x for x, _ in alternate[2]) == tuple(x for x, _ in args[2])

            actual = direct(*args)
            assert type(actual) is tuple and len(actual) == m
            for answer in actual:
                assert type(answer) is tuple and len(answer) == 2
                assert all(type(x) is int for x in answer)
            assert actual == reference(*args), (seed, n, m, h)


def check_projection():
    n, m, horizon = 997, 107, 10**15
    seed = 5197
    board = generate(seed, n, m, horizon)
    verify_inputs(board, n, m, horizon)
    assert board == generate(seed, n, m, horizon)
    links, expenses, queries = board
    short = generate(seed, n, m, 0)
    assert short[:2] == (links, expenses)
    assert short[2] == tuple((x, 0) for x, _ in queries)
    assert 1 < len(set(links)) < n
    assert min(expenses) < 0 < max(expenses)
    assert len({t for _, t in queries}) > 1
    other = generate(seed + 1, n, m, horizon)
    assert links != other[0] and expenses != other[1]
    assert tuple(x for x, _ in queries) != tuple(x for x, _ in other[2])


if __name__ == "__main__":
    hand_example()
    check_small()
    check_projection()
