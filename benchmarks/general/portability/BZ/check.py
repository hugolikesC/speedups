"""Validate the manifest lookups independently of any optimizer."""

from workload import cases, project, special


def endpoints(row):
    _, received, local_first, a, b, _, _, _ = row
    if local_first == 0:
        return a, b
    # The first endpoint in this mode is always the scanning site.
    return (b, a) if received == 1 else (a, b)


def reference(rows, requests):
    results = []
    for ticket in requests:
        source, number = divmod(ticket, 10000)
        for index, row in enumerate(rows):
            if row[5] == number and endpoints(row)[0] == source:
                results.append(index)
                break
        else:
            results.append(-1)
    return tuple(results)


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int for q in requests) and len(set(requests)) > 1
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 8
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        assert row[1] in (0, 1) and row[2] in (0, 1)
        a, b = endpoints(row)
        assert a != b and 1 <= a <= 99 and 1 <= b <= 99
        assert 1 <= row[5] <= 9999 and row[6] > 0 and row[7] > 0
        key = project(row)
        assert type(key) is int and divmod(key, 10000) == (a, row[5])
        keys.add(key)
    assert len(keys) < len(rows)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == reference(rows, requests)
    assert -1 in result and any(i >= 0 for i in result)
    return result


def synthetic():
    # A receipt reaches the database first. An opposite shipment has the
    # same slip number and a different issuer. Include both endpoint layouts.
    start = ((10, 1, 1, 99, 1, 9999, 1, 41),
             (11, 0, 1, 99, 1, 9999, 1, 52),
             (12, 0, 0, 1, 99, 9999, 1, 41),
             (13, 1, 0, 99, 1, 9999, 1, 52))
    middle = tuple((8, 0, 1, 3, 5, 4, i, 20) for i in range(1, 252))
    rows = start + middle + ((9, 0, 0, 2, 1, 1, 1, 8),)
    requests = (19999, 999999, -1, 20001, 30004, 0, 19999, 999999,
                10000, 20001, -(1 << 30), (1 << 30)-1)
    assert check(rows, requests) == (0, 1, -1, 255, 4, -1, 0, 1, -1, 255, -1, -1)
    check(rows[::-1], requests[::-1])


def main():
    synthetic()
    previous = None
    saved = []
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and list(sample) == ["ordinary", "adverse"]
        assert sample == cases(seed)
        if previous is not None:
            for name in sample:
                assert all(a != b for a, b in zip(sample[name], previous[name]))
        previous = sample
        for name, pair in sample.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert {(r[1], r[2]) for r in rows} == {(0, 0), (0, 1), (1, 0), (1, 1)}
            answer = check(rows, requests)
            missing = answer.count(-1)
            if name == "ordinary":
                assert missing == 3
            else:
                assert 16 <= missing <= 20
                assert all(i < 0 or rows[i][1] == 1 for i in answer)
            saved.append((answer, reference(rows, requests)))
            print(seed, name, len(rows), "scans", len(requests), "lookups", missing, "missing")
    assert all(got == want for got, want in saved)


if __name__ == "__main__":
    main()
