"""Independent queue scans, boundary cases and workload checks."""

from workload import cases, project, special


def reference(rows, requests):
    hits = []
    for wanted in requests:
        group, urgency = divmod(wanted, 5)
        for i, row in enumerate(rows):
            if row[1] != group:
                continue
            if row[2] <= urgency and row[3] <= urgency and urgency in (row[2], row[3]):
                hits.append(i)
                break
        else:
            hits.append(-1)
    return tuple(hits)


def check(rows, requests):
    expected = reference(rows, requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    for row in rows:
        key = project(row)
        assert type(key) is int
        assert divmod(key, 5) == (row[1], sorted(row[2:])[-1])
    return actual


def main():
    previous = {}
    for seed in (1, 2):
        batch = cases(seed)
        assert tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, pair in batch.items():
            rows, requests = pair
            assert type(pair) is type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert all(type(row) is tuple and len(row) == 4 for row in rows)
            assert all(type(v) is int and 0 <= v < 2**30 for row in rows for v in row)
            assert all(type(x) is int and 0 <= x < 2**30 for x in requests)
            assert len(set(requests)) > 1
            assert len(set(map(project, rows))) < len(rows)
            assert {r[2] for r in rows} == set(range(5))
            assert len({r[0] for r in rows}) < len(rows)
            answer = check(rows, requests)
            assert -1 in answer and any(i >= 0 for i in answer)
            assert pair != previous.get(name)
            previous[name] = pair
            print(seed, name, len(rows), "rows", len(requests), "requests",
                  answer.count(-1), "missing")

    rows = ((9, 7, 1, 4), (9, 8, 4, 4), (2, 7, 1, 0), (4, 7, 1, 4))
    assert check(rows, (39, 44, 36, 36, 37, -1, 39)) == (0, 1, 2, 2, -1, -1, 0)
    assert check((), (0, -1)) == (-1, -1)
    assert check(rows, ()) == ()
    grid = tuple((level, 0, 0, level) for level in range(5))
    assert check(grid + grid, (4, 0, 1, 3, 2, 5)) == (4, 0, 1, 3, 2, -1)
    print("ok")


if __name__ == "__main__":
    main()
