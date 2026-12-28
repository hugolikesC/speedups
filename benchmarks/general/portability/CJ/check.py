"""Verify station lookups by converting each requested UTC time to local time."""

from workload import cases, project, special


def matches(row, wanted):
    utc_minute, site = divmod(wanted, 1000)
    if site != row[0]:
        return False
    local = utc_minute + row[3]
    if row[5]:
        local += row[4]
    return divmod(local, 1440) == (row[1], row[2])


def check_batch(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000 and len(set(requests)) > 1
    assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in requests)
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        key = project(row)
        assert type(key) is int and matches(row, key)
        keys.add(key)
    assert len(keys) < len(rows)
    expected = tuple(next((i for i, row in enumerate(rows) if matches(row, key)), -1)
                     for key in requests)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected and -1 in answer
    return answer, expected


def edges():
    # Two different local labels and readings represent the same station and start.
    a = (17, 1, 0, 570, 10, 1, 215, 44, 0)
    b = (17, 0, 860, 0, 10, 0, 217, 48, 1)
    c = (18, 0, 860, 0, 10, 0, 215, 44, 0)
    d = (17, 0, 15, 60, 15, 1, -31, 90, 0)
    e = (999, 0, 1439, -60, 5, 0, 9, 80, 2)
    rows = (c, a, b, d) + (b,) * 251 + (e,)
    assert project(a) == project(b) == 860017
    assert project(d) == -59983 and project(e) == 1499999
    asks = (1499999, 860017, -59983, 860018, 860017, 861017) * 2
    got, _ = check_batch(rows, asks)
    assert got == (255, 1, 3, 0, 1, -1) * 2
    check_batch(rows[::-1], asks[::-1])
    check_batch(rows, tuple(1000 * i + 1 for i in range(12)))
    assert special(rows, (860018, 860017) * 6) == (0, 1) * 6


def main():
    saved = []
    prior = {}
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, payload in batch.items():
            assert type(payload) is tuple and len(payload) == 2
            assert payload != prior.get(name)
            rows, requests = payload
            assert {r[3] for r in rows} == {0, 570, 600}
            assert {r[4] for r in rows} == {5, 10, 15, 30}
            assert {r[5] for r in rows} == {0, 1}
            result = check_batch(rows, requests)
            saved.append(result)
            misses = result[0].count(-1)
            assert misses == (1 if name == "ordinary" else 11)
            print(seed, name, len(rows), "rows", len(requests), "requests", misses, "missing")
        prior = batch
    edges()
    assert all(answer == expected for answer, expected in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
