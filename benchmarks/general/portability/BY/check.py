"""Independent checks for complete station page exports."""

from itertools import product

from workload import cases, compute, special


def nearest(value, divisor):
    units, remainder = divmod(abs(value), divisor)
    if 2 * remainder >= divisor:
        units += 1
    return -units if value < 0 else units


def reference(row):
    station, page, sample, mask, c, speed, old, new = row
    minutes = page - sample
    readings = [nearest(c, 10), nearest(9 * speed, 25), (new - old) * 2]
    usable = [bool(mask & 1), bool(mask & 2), bool(mask & 4) and old <= new]
    if minutes > 14:
        status = 2
        usable = [False] * 3
    else:
        status = 0 if all(usable) else 1
    values = tuple(v if ok else -9999 for v, ok in zip(readings, usable))
    return (station, status, minutes) + values


def verify(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 8
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        station, page, report, flags, c, wind, old, new = row
        assert station > 0 and 0 <= report <= page and 0 <= flags <= 7
        assert -10000 <= c <= 10000 and min(wind, old, new) >= 0
    expected = tuple(map(reference, rows))
    for result in (tuple(map(compute, rows)), special(rows, requests)):
        assert type(result) is tuple and len(result) == len(expected)
        for answer, correct in zip(result, expected):
            assert type(answer) is tuple and len(answer) == 6
            assert all(type(x) is int for x in answer)
            assert answer == correct, (answer, correct)
    return result, expected


def boundaries():
    rows = tuple((101, 60, 60 - age, mask, temp, speed, 10, now)
                 for age, mask, temp, speed, now in product(
                     (0, 14, 15, 16), range(8), (-15, -5, -4, 4, 5, 15),
                     (1, 2), (9, 17)))
    verify(rows, ())
    assert compute((101, 70, 67, 7, -125, 250, 8, 11)) == (101, 0, 3, -13, 90, 6)
    assert compute((102, 70, 70, 7, 0, 0, 9, 9)) == (102, 0, 0, 0, 0, 0)
    assert compute((103, 70, 55, 7, 0, 0, 9, 9)) == (103, 2, 15, -9999, -9999, -9999)


def main():
    saved = []
    earlier = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            assert earlier is None or pair != earlier[name]
            rows, requests = pair
            result, expected = verify(rows, requests)
            saved.append((result, expected))
            assert len(rows) == 480
            assert {entry[1] for entry in result} == {0, 1, 2}
            assert any(r[7] < r[6] for r in rows)
            assert any(a[3:] != b[3:] for a, b in zip(result, result[24:]))
            for index, row in enumerate(rows):
                assert row[:2] == (101 + index % 24, 90 + index // 24)
                if index >= 24:
                    previous = rows[index - 24]
                    assert previous[2] <= row[2]
                    if previous[2] == row[2]:
                        assert previous[2:] == row[2:]
        earlier = data
    boundaries()
    assert all(reply == expected for reply, expected in saved)
    print("Complete exports and boundary checks passed.")


if __name__ == "__main__":
    main()
