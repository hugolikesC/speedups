"""Check both transit lookup jobs and independently constructed fare lists."""

from workload import cases, project, special


def reference(rows, requests):
    answer = []
    for wanted in requests:
        for index, (_, _, _, destination) in enumerate(rows):
            if destination == wanted:
                answer.append(index)
                break
        else:
            answer.append(-1)
    return tuple(answer)


def check(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert rows == tuple(sorted(rows))
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        key = project(row)
        assert type(key) is int and key == row[3]
    assert all(type(x) is int for x in requests)
    assert len(set(requests)) > 1
    assert len({row[3] for row in rows}) < len(rows)
    expected = reference(rows, requests)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected and -1 in got
    return got


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"][0] == jobs["adverse"][0]
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            got = check(rows, requests)
            assert (len(rows), len(requests)) == (640, 64)
            assert len({r[3] for r in rows}) == 520
            assert (len(set(requests)), got.count(-1)) == (
                (7, 1) if name == "ordinary" else (64, 8))
            saved.append((got, reference(rows, requests)))
    for name in ("ordinary", "adverse"):
        assert all(a != b for a, b in zip(cases(1)[name], cases(2)[name]))

    # Equal prices break ties by shorter travel, then lower route code.
    lo, hi = -(1 << 30), (1 << 30) - 1
    rows = ((100, 8, 2, lo), (100, 8, 3, lo), (100, 9, 1, lo),
            (105, 5, 4, lo)) + tuple((200, i, i, 0) for i in range(1, 252))
    rows += ((250, 25, 8, hi),)
    queries = (hi, lo, 0, -1, lo, 123) * 2
    assert check(rows, queries) == (255, 0, 4, -1, 0, -1) * 2
    assert check(rows, tuple(range(10, 22))) == (-1,) * 12
    assert all(got == expected for got, expected in saved)
    print("Transit fare lookup checks passed.")


if __name__ == "__main__":
    main()
