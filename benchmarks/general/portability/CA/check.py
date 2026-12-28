"""Standalone differential checks for the catalog import."""

from fractions import Fraction

from workload import cases, compute, special


class Indexed:
    """Expose only integer indexing for the row function."""

    def __init__(self, row):
        self.row = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 7
        return self.row[i]

    def __iter__(self):
        raise AssertionError("Iteration is outside the row interface")


def reference(row):
    width, height, tag, local, embedded, device, modified = row
    utc, source = modified, 2
    if local != -1:
        for choice, offset in enumerate((embedded, device)):
            if offset != 1440:
                source = choice
                utc = local - offset * 60
                break
    day = utc // 86400
    scale = min(Fraction(1), Fraction(512, max(width, height)))
    a, b = (max(1, int(length * scale + Fraction(1, 2)))
            for length in (width, height))
    if tag in (5, 6, 7, 8):
        a, b = b, a
    return day, utc - day * 86400, source, max(1, tag), a, b


def verify(rows):
    expected = tuple(reference(r) for r in rows)
    answers = special(rows, ())
    for result in (answers, tuple(map(compute, rows)), tuple(compute(Indexed(r)) for r in rows)):
        assert type(result) is tuple and result == expected
        for value in result:
            assert type(value) is tuple and len(value) == 6
            assert all(type(x) is int for x in value)
    return answers, expected


def validate(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        w, h, tag, local, embedded, device, modified = row
        assert 1 <= w <= 65535 and 1 <= h <= 65535 and 0 <= tag <= 8
        assert -1 <= local <= 800000000 and 0 <= modified <= 800000000
        assert all(z == 1440 or -840 <= z <= 840 for z in (embedded, device))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ('ordinary', 'adverse')
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            validate(rows, requests)
            if previous is not None:
                assert previous[name] != pair
            saved.append(verify(rows))
            assert {x[2] for x in saved[-1][0]} == {0, 1, 2}
            print(seed, name, len(rows))
        assert data == cases(seed)
        previous = data

    sizes = ((1, 65535), (65535, 1), (3, 1024), (513, 512),
             (512, 511), (1536, 1536), (640, 480), (1, 1))
    clocks = ((0, 60, -60, 123), (86399, -840, 0, 1), (86400, 1440, 345, 2),
              (0, 1440, 1440, 0), (-1, 0, -60, 86400), (800000000, 840, 0, 0),
              (-1, 1440, 1440, 800000000), (86400, 0, 60, 9))
    edges = tuple((w, h, tag, *clock) for w, h in sizes
                  for tag in range(9) for clock in clocks)
    validate(edges, ())
    saved.append(verify(edges))
    saved.append(verify(edges[::-1]))
    assert compute((3, 1024, 6, 0, 60, 0, 123)) == (-1, 82800, 0, 6, 512, 2)
    assert all(got == expected for got, expected in saved)
    print("Catalog checks passed.")


if __name__ == '__main__':
    main()
