"""Independent checks for the rental inventory report."""

from workload import cases, project, special


def reference(row):
    _, depot, item, owned, busy, repair, demand = row
    available = owned - busy - repair
    return 0 if demand <= available else depot * 100 + item


def verify(rows, requests):
    keys = tuple(reference(row) for row in rows)
    for row, key in zip(rows, keys):
        actual = project(row)
        assert type(actual) is int and actual == key
    want = tuple(next((i for i, key in enumerate(keys) if key == q), -1)
                 for q in requests)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == want
    return keys, answer


def monthly(job):
    assert type(job) is tuple and len(job) == 2
    rows, requests = job
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int and -(1 << 30) <= q < (1 << 30) for q in requests)
    assert 1 < len(set(requests)) < len(requests)
    next_busy = {}
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and 0 <= x < (1 << 30) for x in row)
        day, depot, item, owned, busy, repair, demand = row
        assert (day, depot, item) == (1 + i // 48, 1 + i % 48 // 12, 1 + i % 12)
        assert busy == next_busy.get((depot, item), 0)
        assert busy + repair <= owned
        next_busy[depot, item] = min(demand, owned - busy - repair)
    keys, answer = verify(rows, requests)
    assert -1 in answer and any(i >= 0 for i in answer)
    positive = [k for k in keys if k]
    assert len(positive) > len(set(positive))
    return answer


def edges():
    rows = (
        (1, 2, 4, 8, 3, 1, 4),   # exact fit
        (1, 1, 4, 8, 3, 1, 5),   # one unit short
        (2, 1, 4, 8, 4, 0, 7),   # later shortage
        (2, 2, 4, 8, 4, 4, 1),   # no units free
        (3, 1, 99, 0, 0, 0, 0),
    )
    assert verify(rows, (204, 104, 199, 0, 104, -2))[1] == (3, 1, -1, 0, 1, -1)
    verify(rows[1:4], (0, 104, 204))
    verify(rows[:1], (204, 0))
    verify((), (104, 0))
    verify(rows, ())


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        a, b = jobs.values()
        assert a[1] == b[1] and a[0][:21 * 48] == b[0][:21 * 48]
        assert a[0][21 * 48:] != b[0][21 * 48:]
        for pair in jobs.values():
            saved.append((pair, monthly(pair)))
        assert cases(seed) == jobs
    edges()
    for i in range(2):
        assert saved[i][0] != saved[i + 2][0]
        assert saved[i][1] != saved[i + 2][1]
    for pair, previous in saved:
        assert previous == special(*pair)
    print("ok")


if __name__ == "__main__":
    main()
