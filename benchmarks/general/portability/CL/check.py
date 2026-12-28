"""Check the catalog interface without any external optimizer."""

from workload import cases, project, special


def reference_key(row):
    stamp, offset, w, h, turns = row
    day, _ = divmod(stamp + offset, 1440)
    for _ in range(turns):
        w, h = h, w
    if w > h:
        return day * 3
    if h > w:
        return day * 3 + 1
    return day * 3 + 2


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000
    assert all(type(k) is int and -(1 << 30) <= k < (1 << 30) for k in requests)
    keys = []
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        assert row[2] > 0 and row[3] > 0 and 0 <= row[4] <= 3
        key = project(row)
        assert type(key) is int and key == reference_key(row)
        keys.append(reference_key(row))
    assert len(set(keys)) < len(rows)
    assert len(set(requests)) > 1
    expected = tuple(next((i for i, key in enumerate(keys) if key == k), -1)
                     for k in requests)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    return got, expected


def main():
    saved = []
    catalogs = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for pair in data.values():
            assert type(pair) is tuple and len(pair) == 2
            result, expected = verify(*pair)
            assert -1 in result and any(i >= 0 for i in result)
            saved.append((result, expected))
        assert data["ordinary"][0] == data["adverse"][0]
        assert len(data["ordinary"][1]) == len(data["adverse"][1])
        catalogs.append(data)
    for name in catalogs[0]:
        assert all(a != b for a, b in zip(catalogs[0][name], catalogs[1][name]))

    # Local minutes -1, 0, 1439 and 1440 include rotations and repeated keys.
    samples = ((59, -60, 8, 4, 0), (-60, 60, 8, 4, 1),
               (1379, 60, 5, 5, 3), (1500, -60, 4, 8, 2),
               (100, 0, 4, 8, 3), (90, 0, 4, 8, 0),
               (-1380, -60, 7, 7, 1), (-1441, 0, 4, 8, 0))
    assert tuple(map(project, samples)) == (-3, 1, 2, 4, 0, 1, -1, -5)
    rows = samples * 32
    request = (-1, 4, -3, 2, 0, -5, 1, 1, 3, 2, 5, -3)
    assert verify(rows, request)[0] == (6, 3, 0, 2, 4, 7, 1, 1, -1, 2, -1, 0)
    verify(rows[::-1], tuple(map(project, samples)) * 2)
    verify(rows, tuple(range(100, 115)))
    assert all(reply == expected for reply, expected in saved)
    print("Both catalogs and the independent boundary checks passed")


if __name__ == "__main__":
    main()
