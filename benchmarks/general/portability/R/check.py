"""Independent report checks with direct scans and calendar boundary cases."""

from collections import Counter

from workload import cases, project, special


def matches(row, key):
    """Unpack the requested cell and test its time window directly."""
    group, band = divmod(key, 10)
    day, route = divmod(group, 100)
    delivered, _, promised, assigned = row
    if assigned != route or not (day * 1440 <= promised < (day + 1) * 1440):
        return False
    if band == 0:
        return delivered <= promised
    if band == 1:
        return promised < delivered < promised + 60
    return band == 2 and delivered >= promised + 60


def verify(rows, requests):
    expected = tuple(next((i for i, row in enumerate(rows) if matches(row, key)), -1)
                     for key in requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    for row in rows:
        key = project(row)
        assert type(key) is int and matches(row, key)
    return actual


def integer(x):
    return type(x) is int and -(1 << 30) <= x < (1 << 30)


def week(pair, adverse):
    assert type(pair) is tuple and len(pair) == 2
    rows, requests = pair
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(row) is tuple and len(row) == 4 and all(map(integer, row))
               for row in rows)
    assert all(map(integer, requests)) and len(set(requests)) == len(requests)
    assert rows == tuple(sorted(rows))
    assert len({row[1] for row in rows}) == len(rows)

    counts = Counter((due // 1440, route) for _, _, due, route in rows)
    days = range(min(counts)[0], min(counts)[0] + 7)
    routes = range(11, 19)
    assert set(counts) == {(day, route) for day in days for route in routes}
    for (day, _), count in counts.items():
        minimum = 36 if adverse and day in days[-2:] else 18
        assert minimum <= count <= minimum + 6
    assert tuple(divmod(key, 10) for key in requests) == tuple(
        (100 * d + r, 2) for d in reversed(days) for r in routes)

    result = verify(rows, requests)
    assert -1 in result and any(i >= 0 for i in result)
    # Normal stops are spaced at least 20 minutes apart. Only the delay
    # can cause a severe miss. With 36 stops even the minimum service time
    # consumes nine hours, an hour beyond the last promised delivery.
    hits = Counter(key // 1000 for key, i in zip(requests, result) if i >= 0)
    for day in days:
        assert hits[day] == (8 if adverse and day in days[-2:] else 1)
    repeated = Counter(map(project, rows))
    assert any(repeated[key] > 1 for key in requests)
    # Exercise the other bands on the same log, with repeats and misses.
    mixed = tuple(key - i % 3 for i, key in enumerate(requests)) + requests[:2] + (-1,)
    verify(rows, mixed)
    assert special(rows, requests) == result
    print(len(rows), "scans,", len(result), "cells,", result.count(-1), "empty")
    return tuple(row for row in rows if row[2] // 1440 in days[:5])


def edges():
    # The first six promises belong to day zero, even after midnight.
    rows = ((1438, 1, 1439, 1), (1439, 2, 1439, 1), (1440, 3, 1439, 1),
            (1498, 4, 1439, 1), (1499, 5, 1439, 1), (1499, 6, 1439, 1),
            (1500, 7, 1440, 1), (1501, 8, 1440, 99))
    assert verify(rows, (12, 1012, 12, 1992, 2, -8)) == (4, 6, 4, 7, -1, -1)
    assert verify(rows, (10, 11, 12, 15, -1)) == (0, 2, 4, -1, -1)
    assert verify(rows, ()) == ()
    assert verify((), (2,)) == (-1,)


def main():
    previous = None
    for seed in (1, 2):
        runs = cases(seed)
        assert type(runs) is dict and tuple(runs) == ("ordinary", "adverse")
        assert cases(seed) == runs
        if previous is not None:
            for name in runs:
                assert previous[name][0] != runs[name][0]
                assert previous[name][1] != runs[name][1]
        early = week(runs["ordinary"], False)
        assert week(runs["adverse"], True) == early
        assert runs["ordinary"][1] == runs["adverse"][1]
        previous = runs
    edges()
    print("Delivery report checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so assertions are active.")
    main()
