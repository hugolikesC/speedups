"""Differential checks for stop and fare lookups."""

from random import Random

from workload import cases, project, special


def decoded(row):
    cents = row[5] * row[3]
    if row[4] == 1:
        cents -= row[6] * row[3]
    return row[2], cents


def reference(rows, requests):
    answers = []
    for request in requests:
        wanted = divmod(request, 10_000)
        for i, row in enumerate(rows):
            if decoded(row) == wanted:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def integer(x):
    return type(x) is int and -(2**30) <= x < 2**30


def verify(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000
    assert all(integer(k) for k in requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 7 and all(map(integer, row))
        key = project(row)
        assert integer(key) and divmod(key, 10_000) == decoded(row)
    expected = reference(rows, requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual


def edges():
    # The first two rows encode the same payment with different devices.
    rows = (
        (8, 1, 101, 5, 1, 50, 25),
        (3, 1, 101, 1, 0, 125, 125),
        (8, 2, 101, 5, 1, 50, 50),
        (3, 2, 102, 1, 0, 0, 250),
        (9, 1, 101, 5, 0, 50, 0),
        (4, 1, 102, 1, 1, 250, 125),
    )
    rows += tuple((6, i, 103, 1, 0, 300, 0) for i in range(1, 250))
    rows += ((7, 1, 99999, 1, 1, 9999, 0),)
    requests = (1_020_000, 1_010_125, 1_010_250, 1_010_000, 1_010_125,
                1_020_125, 1_020_250, 999_999_999, 1_030_300, 1_020_250,
                1_010_125, 1_010_005)
    saved = verify(rows, requests)
    verify(rows, requests[:6] * 3)
    verify(rows, (1_020_250, 1_010_005) * 6)
    assert saved == (3, 0, 4, 2, 0, 5, -1, 255, 6, -1, 0, -1)


def main():
    edges()
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        draw = Random(seed).random
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            if previous is not None:
                assert pair[0] != previous[name][0] and pair[1] != previous[name][1]
            rows, requests = pair
            assert len({decoded(row) for row in rows}) < len(rows)
            assert len({row[3:5] for row in rows}) == 4
            answers = verify(rows, requests)
            assert 0 < answers.count(-1) < len(requests)
            assert len(set(requests)) > 1
            sample = tuple(requests[int(draw() * len(requests))] for _ in range(48))
            verify(tuple(reversed(rows)), sample + sample)
            assert special(rows, requests) == answers
            print(seed, name, len(rows), "rows", len(requests), "queries",
                  answers.count(-1), "missing")
        assert jobs["ordinary"][1] == jobs["adverse"][1]
        previous = jobs
    print("Checks passed.")


if __name__ == "__main__":
    main()
