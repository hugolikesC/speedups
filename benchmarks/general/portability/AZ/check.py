"""Differential tests for numbered proof lines."""

from workload import cases, project, special


def reference(rows, number):
    page, slot = divmod(number - 1, 48)
    start = 600 + slot * 140
    for i, row in enumerate(rows):
        if row[0] == page and start <= row[2] + row[4] < start + 140:
            return i
    return -1


def verify(sample):
    assert type(sample) is tuple
    rows, requests = sample
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int and -(1 << 30) <= q < 1 << 30 for q in requests)
    assert len(set(requests)) > 1
    numbers = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(v) is int and -(1 << 30) <= v < 1 << 30 for v in row)
        page, x, y, width, correction = row
        assert page >= 0 and 720 <= x < x + width <= 5400
        adjusted = y + correction
        assert 600 <= adjusted < 7320
        line = project(row)
        assert type(line) is int
        assert line == page * 48 + sum(adjusted >= top for top in range(600, 7320, 140))
        numbers.add(line)
    assert len(numbers) < len(rows)
    expected = tuple(reference(rows, q) for q in requests)
    assert -1 in expected and any(i >= 0 for i in expected)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    return got, expected


def main():
    first = cases(1)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, sample in jobs.items():
            rows, notes = sample
            if seed == 2:
                assert rows != first[name][0] and notes != first[name][1]
            answer, expected = verify(sample)
            saved.append((answer, expected))
            print(seed, name, len(rows), len(notes), "missing", answer.count(-1))
        assert cases(seed) == jobs

    # Out of page order, exact band edges, both signs of correction and a
    # later leftmost run that must not displace the first stored run.
    head = ((1, 720, 600, 60, 0), (0, 900, 740, 50, -1),
            (0, 720, 739, 60, 1), (0, 720, 600, 50, 0),
            (0, 720, 7319, 50, 0), (2, 720, 880, 50, -140))
    rows = head + (head[2],) * 250
    notes = (1, 2, 48, 49, 50, 97, 98, 2, 1, 0, -1, 999)
    answer, _ = verify((rows, notes))
    assert answer == (1, 2, 4, 0, -1, -1, 5, 2, 1, -1, -1, -1)
    assert all(answer == expected for answer, expected in saved)
    print("All proof checks passed.")


if __name__ == "__main__":
    main()
