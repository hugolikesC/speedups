"""Independent checks of the weather station lookup application."""

from workload import cases, project, special


def _key(row):
    # Count the thresholds crossed by at least one of the three readings.
    band = sum(any(gust >= edge for gust in row[2:])
               for edge in (50, 100, 150, 200, 250))
    return 6 * row[1] + band


def _check(rows, requests):
    reference = tuple(map(_key, rows))
    for row, key in zip(rows, reference):
        actual = project(row)
        assert type(actual) is int and actual == key
    expected = tuple(next((i for i, key in enumerate(reference) if key == q), -1)
                     for q in requests)
    reply = special(rows, requests)
    assert type(reply) is tuple and all(type(i) is int for i in reply)
    assert reply == expected
    return reply


def main():
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and job != previous.get(name)
            rows, requests = job
            assert type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert all(type(q) is int and -(1 << 30) <= q < 1 << 30 for q in requests)
            assert len(set(requests)) > 1
            for i, row in enumerate(rows):
                assert type(row) is tuple and len(row) == 5
                assert all(type(x) is int and 0 <= x < 1 << 30 for x in row)
                assert row[:2] == (15 * (i // 12), i % 12)
            assert len(set(map(_key, rows))) < len(rows)
            reply = _check(rows, requests)
            assert -1 in reply and max(reply) >= 0
            assert _check(rows, requests[::-1]) == reply[::-1]
        previous = jobs

    # Boundaries, ties, open top band, different peak positions and repeated keys.
    rows = []
    for value in (0, 49, 50, 99, 100, 149, 150, 199, 200, 249, 250, 500):
        for station in (0, 5, 11):
            for samples in ((value, 0, 0), (0, value, 0), (0, 0, value),
                            (value, value, value)):
                rows.append((15 * (len(rows) // 12), station, *samples))
    queries = (71, 0, 30, 1, 71, -1, 72, 12, 36, 5, 30, 66)
    _check(tuple(rows * 2), queries)
    _check(tuple(reversed(rows * 2)), queries)
    print("Both suites and independent first-match checks passed.")


if __name__ == "__main__":
    main()
