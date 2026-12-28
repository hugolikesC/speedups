"""Independent first-location checks for the transfer lookup."""

from workload import cases, project, special


def verify(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    labels = []
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        aisle, bay, level, sku, cartons = row
        assert min(aisle, bay, level, cartons) > 0
        key = project(row)
        assert type(key) is int and key == sku
        labels.append(sku)
    assert len(set(labels)) < len(labels)
    expected = []
    for wanted in requests:
        assert type(wanted) is int
        try:
            expected.append(labels.index(wanted))
        except ValueError:
            expected.append(-1)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(index) is int for index in got)
    assert got == tuple(expected)
    return got, tuple(expected)


def main():
    saved = []
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and list(jobs) == ["ordinary", "adverse"]
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert len(rows) == 1024 and len(requests) == 64
            assert len({row[3] for row in rows}) == 800
            assert len({row[:3] for row in rows}) == 1024
            if prior is not None:
                assert prior[name][0] != rows and prior[name][1] != requests
            got, expected = verify(rows, requests)
            saved.append((got, expected))
            hits = set(got) - {-1}
            if name == "ordinary":
                assert got.count(-1) == 2 and 1 < len(hits) <= 16
            else:
                assert got.count(-1) == 8 and len(set(requests)) == 64
            print(seed, name, "matched codes", len(hits), "absent lines", got.count(-1))
        prior = jobs

    # Duplicate nonadjacent bins, last-bin match, absent lines and early finish.
    rows = tuple((1 + i // 64, 1 + i // 4 % 16, 1 + i % 4,
                  700 if i in (0, 192) else 700 + i, 1) for i in range(256))
    assert verify(rows, (955, 700, 892, 700) * 3)[0] == (255, 0, -1, 0) * 3
    assert verify(rows, (701, 700) * 6)[0] == (1, 0) * 6
    assert verify(rows, (998, 999) * 6)[0] == (-1,) * 12
    assert all(actual == expected for actual, expected in saved)
    print("Transfer checks passed.")


if __name__ == "__main__":
    main()
