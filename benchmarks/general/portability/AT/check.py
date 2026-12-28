"""Validate the catalog and compare batch lookups to interval scans."""

from workload import cases, project, special


def reference(rows, requests):
    moments = tuple(day * 86400000 + clock + correction
                    for _, day, clock, correction, *_ in rows)
    answers = []
    for second in requests:
        start = second * 1000
        for i, stamp in enumerate(moments):
            if start <= stamp < start + 1000:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def verify(rows, requests):
    for row in rows:
        key = project(row)
        assert type(key) is int
        exact = row[1] * 86400000 + row[2] + row[3]
        assert 0 <= exact - 1000 * key < 1000
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == reference(rows, requests)
    return actual


def boundary_checks():
    def capture(camera, day, clock, correction):
        return camera, day, clock, correction, 200, 56, 2000, 50

    rows = (capture(1, 0, 500, -501), capture(2, -1, 86399999, 1),
            capture(2, 0, 0, -1000), capture(1, 0, 86399999, 1),
            capture(1, 0, 1, 1000), capture(1, 0, 999, 0),
            capture(2, 1, 0, -1))
    requests = (86400, -1, 0, 1, 86399, -2, 2, 0, -1)
    saved = verify(rows, requests)
    verify(rows[::-1], requests)
    verify(rows, ())
    verify((), requests)
    assert saved == (3, 0, 1, 4, 6, -1, -1, 1, 0)
    # The later catalog entry has the earlier instant within second zero.
    assert verify((rows[5], rows[1], rows[5]), (0, 0)) == (0, 0)


def main():
    boundary_checks()
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert all(type(t) is int and -2**30 <= t < 2**30 for t in requests)
            assert len(set(requests)) > 1
            for row in rows:
                assert type(row) is tuple and len(row) == 8
                assert all(type(x) is int and -2**30 <= x < 2**30 for x in row)
                assert 0 <= row[2] < 86400000 and min(row[4:]) > 0
            keys = tuple(map(project, rows))
            assert len(set(keys)) < len(keys)
            assert any(keys.count(t) > 1 for t in requests)
            assert 1 < len({row[3] for row in rows}) <= 10
            replies = verify(rows, requests)
            assert -1 in replies and max(replies) >= 0
            verify(rows[::-1], requests[::-1])
            if prior is not None:
                assert rows != prior[name][0] and requests != prior[name][1]
            print(seed, name, len(rows), "rows,", len(requests), "cues,",
                  len(set(keys)), "distinct seconds,", replies.count(-1), "misses")
        prior = jobs
    print("checks passed")


if __name__ == "__main__":
    main()
