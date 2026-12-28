"""Run python3 -B check.py in this directory."""

from workload import cases, compute, special


def reference(row):
    _, minute, groups, valid, rain, gust, old_valid, old_rain, old_gust = row
    regular = early = 0
    for group, period in enumerate((1, 5, 15, 60, 1, 5, 15, 60)):
        bit = 1 << group
        if not valid or not groups & bit:
            continue
        if minute % period == 0:
            regular += bit
        elif old_valid:
            changed = bool(rain) != bool(old_rain)
            if (period in (5, 15) and changed) or (period == 5 and gust >= old_gust + 30):
                early += bit
    return regular, early


def verify(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and requests == ()
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)

    expected = tuple(reference(row) for row in rows)
    batch = special(rows, requests)
    for answers in (batch, tuple(map(compute, rows))):
        assert type(answers) is tuple and answers == expected
        for row, result in zip(rows, answers):
            assert type(result) is tuple and len(result) == 2
            assert all(type(mask) is int and 0 <= mask <= 255 for mask in result)
            regular, early = result
            assert not regular & early
            assert not (regular | early) & ~row[2]
    return batch, expected


def main():
    saved = []
    first = cases(1)
    second = cases(2)
    for seed, data in ((1, first), (2, second)):
        assert type(data) is dict and tuple(data) == ('ordinary', 'adverse')
        assert data == cases(seed)
        for name, pair in data.items():
            assert first[name] != second[name]
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert len(rows) == 600
            ordered = sorted(rows)
            for i, row in enumerate(ordered):
                assert row[:2] == divmod(i, 60)
                if row[1]:
                    assert row[6:] == ordered[i - 1][3:6]
                    assert row[2] == ordered[i - 1][2]
            result = verify(rows, requests)
            assert any(early for _, early in result[0])
            assert any(regular for regular, _ in result[0])
            saved.append(result)

    # Exercise all subscription masks, schedule boundaries, rain transitions,
    # quality gaps and gust changes on either side of the inclusive threshold.
    for minute in (0, 1, 5, 15, 30, 55, 59):
        for valid, prior, rain, old_rain, delta in (
            (1, 1, 0, 0, 29), (1, 1, 2, 1, 30), (1, 1, 0, 0, 31),
            (1, 1, 1, 0, -10), (1, 1, 0, 2, 40), (1, 0, 2, 0, 30),
            (0, 1, 0, 1, 30), (0, 0, 0, 0, 0),
        ):
            rows = tuple((i, minute, i, valid, rain, 80 + delta, prior, old_rain, 80)
                         for i in range(256))
            verify(rows, ())
    assert all(result == expected for result, expected in saved)
    print('OK')


if __name__ == '__main__':
    main()
