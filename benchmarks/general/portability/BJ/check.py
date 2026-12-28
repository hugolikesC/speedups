"""Check the delivery snapshot and compare every reply to a forward search."""

from random import Random

from workload import cases, project, special


VAN = ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16))
LOCKER = ((17, 18), (19, 20), (21, 22), (23, 24))


def reference_lane(row):
    _, mode, route, booked, revised, minutes = row
    if mode == 2:
        return 25
    urgent = revised == 1 or (revised == -1 and booked == 1)
    if mode == 1:
        normal, rush = LOCKER[route]
        return rush if urgent or minutes < 31 else normal
    normal, rush = VAN[route]
    return rush if urgent or minutes < 16 else normal


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int for q in requests) and len(set(requests)) > 1
    keys = []
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        _, mode, route, booked, revision, minutes = row
        assert mode in (0, 1, 2) and booked in (0, 1) and revision in (-1, 0, 1)
        if mode == 2:
            assert route == minutes == -1
        else:
            assert 0 <= route < (8 if mode == 0 else 4) and minutes >= 0
        key = project(row)
        assert type(key) is int and key == reference_lane(row)
        keys.append(key)
    assert len(set(keys)) < len(keys)
    expected = tuple(next((i for i, row in enumerate(rows)
                           if reference_lane(row) == q), -1) for q in requests)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == expected
    return result


def boundaries():
    # Cross all route, priority and revision choices at each cutoff.
    records = []
    for mode, routes, limit in ((0, 8, 15), (1, 4, 30)):
        for route in range(routes):
            for booked in (0, 1):
                for update in (-1, 0, 1):
                    for remaining in (0, limit - 1, limit, limit + 1, 1000):
                        records.append((len(records), mode, route, booked, update, remaining))
    records.extend((500 + 3 * b + u, 2, -1, b, u, -1)
                   for b in (0, 1) for u in (-1, 0, 1))
    requests = (25, 1, 0, -1, 26, 25) + tuple(range(24, 0, -1))
    for seed in (1, 2):
        draw = Random(seed).random
        rows = tuple(sorted(records, key=lambda row: draw()))
        check(rows, requests)
        check(rows[::-1], requests[::-1])

    # Adjacent priority changes and a late duplicate of the first parcel.
    queue = ((11, 0, 0, 1, 0, 16), (12, 0, 0, 1, 0, 15),
             (13, 1, 3, 0, 1, 31), (14, 1, 3, 0, -1, 31))
    rows = queue + tuple((100 + i, 2, -1, 1, -1, -1) for i in range(251)) + (queue[0],)
    assert check(rows, (2, 1, 24, 23, 25, 1, 0, -2) * 12)[:8] == (1, 0, 2, 3, 4, 0, -1, -1)
    rows = tuple((i, 0, 7, 0, -1, 100) for i in range(2047)) + ((2047, 2, -1, 0, 1, -1),)
    assert check(rows, (25, 15, 16, 26) * 14)[:4] == (2047, 0, -1, -1)


def main():
    saved = []
    one, two = cases(1), cases(2)
    for seed, jobs in ((1, one), (2, two)):
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2 and one[name] != two[name]
            rows, requests = job
            answer = check(rows, requests)
            assert -1 in answer and any(i >= 0 for i in answer)
            assert {r[1] for r in rows} == {0, 1, 2}
            assert {r[4] for r in rows} == {-1, 0, 1}
            saved.append((answer, repr(answer)))
            print(seed, name, len(rows), "rows", len(requests), "requests", answer.count(-1), "misses")
    boundaries()
    assert all(repr(answer) == original for answer, original in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
