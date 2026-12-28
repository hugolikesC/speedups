"""Check cover selection independently of the projection and the index."""

from workload import cases, project, special


def in_column(row, column):
    _, _, flag, revision, delivered = row
    return (flag == 0,
            flag == -1,
            flag == 1 and delivered == 0,
            flag == 1 and 0 < delivered < revision,
            flag == 1 and delivered == revision)[column]


def reference(rows, requests):
    result = []
    for request in requests:
        shoot, column = divmod(request, 5)
        for i, row in enumerate(rows):
            if row[0] == shoot and in_column(row, column):
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def verify(job):
    assert type(job) is tuple and len(job) == 2
    rows, requests = job
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(key) is int for key in requests) and len(set(requests)) > 1
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(v) is int and -(2**30) <= v < 2**30 for v in row)
        shoot, frame, flag, current, exported = row
        assert shoot > 0 and frame > 0 and flag in (-1, 0, 1)
        assert 1 <= current and 0 <= exported <= current
        key = project(row)
        assert type(key) is int and key // 5 == shoot and in_column(row, key % 5)
        keys.add(key)
    assert len(keys) < len(rows)
    expected = reference(rows, requests)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert -1 in expected and result == expected
    return result, expected


def edges():
    # A previously delivered image can be rejected or returned to review.
    # Frame order is deliberately different from catalog order.
    rows = ((7, 90, 1, 4, 3), (8, 91, 1, 6, 6), (7, 1, 1, 4, 1),
            (7, 11, -1, 7, 7), (7, 12, 0, 9, 2), (7, 22, 1, 2, 0))
    rows += tuple((9, i, 0, 1, 0) for i in range(1, 250))
    rows += ((7, 99, 1, 1, 1),)
    requests = (38, 39, 44, 35, 36, 37, -1, 50, 38, 39, 45, 40)
    answer, _ = verify((rows, requests))
    assert answer == (0, 255, 1, 4, 3, 5, -1, -1, 0, 255, 6, -1)
    verify((rows[::-1], requests * 8))


def main():
    held = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            rows, requests = job
            if previous:
                assert rows != previous[name][0] and requests != previous[name][1]
            shoots = tuple(dict.fromkeys(row[0] for row in rows))
            pages = shoots if name == "ordinary" else shoots[:3]
            assert tuple(divmod(k, 5) for k in requests) == tuple(
                (shoot, col) for shoot in pages for col in range(5))
            pair = verify(job)
            held.append(pair)
            print(seed, name, len(rows), len(requests), pair[0].count(-1))
        previous = jobs
    edges()
    assert all(a == b for a, b in held)
    print("First positions, column membership, order and types agree.")


if __name__ == "__main__":
    main()
