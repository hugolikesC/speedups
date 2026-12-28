"""Standalone schedule, projection, and first-hit checks."""

from workload import cases, project, special


def reference(row):
    hours = row[5] - row[4]
    tier = (1 if hours <= 4 else 2 if hours <= 8 else 3 if hours <= 24
            else 4 if hours <= 72 else 5 if hours <= 168 else 6 if hours <= 720 else 7)
    return row[2] * 10 + tier


def compare(rows, requests):
    expected = tuple(next((i for i, row in enumerate(rows) if reference(row) == key), -1)
                     for key in requests)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(pos) is int for pos in result)
    assert result == expected
    return result


def generated():
    histories = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(rows) is tuple and type(requests) is tuple
            assert len(rows) == 768 and len(requests) == (64 if name == "ordinary" else 91)
            assert len(rows) * len(requests) <= 120000
            assert all(type(q) is int and 0 < q < 2**30 for q in requests)
            assert len(set(requests)) > 1
            orders = {}
            labels = []
            for row in rows:
                assert type(row) is tuple and len(row) == 7
                assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
                assert row[4] <= row[6] < row[5] and 2048 <= row[6] < 2216
                orders.setdefault(row[0], []).append(row)
                key = project(row)
                assert type(key) is int and key == reference(row)
                labels.append(key)
            assert rows == tuple(sorted(rows, key=lambda r: (r[6], r[0], r[1])))
            assert len(orders) == 384
            for a, b in orders.values():
                assert {a[1], b[1]} == {1, 2} and a[2] != b[2] and a[3:6] == b[3:6]
            assert len(set(labels)) < len(rows)
            answer = compare(rows, requests)
            assert -1 in answer and any(i >= 0 for i in answer)
            if name == "ordinary":
                assert len(set(requests)) < len(requests)
                assert {k % 10 for k in labels} == set(range(1, 8))
            else:
                assert answer.count(-1) >= 59
            histories.append((rows, requests, answer))
            print(seed, name, "rows", len(rows), "queries", len(requests),
                  "distinct groups", len(set(labels)), "missing", answer.count(-1))
    for earlier, later in zip(histories[:2], histories[2:]):
        assert all(x != y for x, y in zip(earlier, later))
    for rows, requests, answer in histories:
        assert compare(rows, requests[::-1]) == answer[::-1]


def edges():
    for lead in range(1, 1442):
        row = (7, 1, 42, 9, 100, 100 + lead, 100)
        assert type(project(row)) is int and project(row) == reference(row)
    # Start time does not define the service tier. Ties follow input order.
    rows = ((9, 1, 2, 8, 18, 26, 21),
            (7, 1, 2, 1, 20, 24, 21),
            (8, 1, 2, 2, 15, 23, 21),
            (3, 2, 12, 3, 12, 900, 22))
    assert compare(rows, (22, 21, 127, -1, 22, 0)) == (0, 1, 3, -1, 0, -1)
    assert compare(rows[::-1], (22, 21, 127)) == (1, 2, 0)
    assert compare(rows, ()) == ()
    assert compare((), (11, 11)) == (-1, -1)


if __name__ == "__main__":
    edges()
    generated()
    print("Schedule and first-position checks passed")
