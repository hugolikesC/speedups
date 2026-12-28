"""Check display values with exact rational arithmetic and an index-only row."""

from fractions import Fraction
from math import floor

from workload import cases, compute, special


def reference(row):
    measure, system = row[3:5]
    channel = (row[5:8], row[8:11], row[11:14], row[14:17])[measure]
    hours, x, y = channel
    code = ((0, 1), (2, 3), (4, 5), (6, 6))[measure][system]

    def display(raw):
        if not hours:
            return 0
        if measure == 0:
            celsius = Fraction(raw, 100)
            degrees = celsius * 9 / 5 + 32 if system else celsius
            scaled = degrees * 10
        elif measure == 1:
            mm = Fraction(raw, 100)
            scaled = mm / Fraction(254, 10) * 100 if system else mm * 10
        elif measure == 2:
            metres_per_second = Fraction(raw, 100)
            if system:
                miles_per_hour = metres_per_second * 3600 / Fraction(1609344, 1000)
                scaled = miles_per_hour * 10
            else:
                scaled = metres_per_second * 10
        else:
            scaled = Fraction(raw, 10)
        return floor(scaled + Fraction(1, 2))

    return code, hours, display(x), display(y)


class Indexed:
    """Disallow common sequence operations other than integer indexing."""
    def __init__(self, data):
        self.data = data

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 17
        return self.data[i]

    def reject(self, *args):
        raise AssertionError("Access outside the indexing contract")

    __iter__ = __len__ = __hash__ = __bool__ = __eq__ = __ne__ = reject


def exact(got, expected):
    assert type(got) is tuple and len(got) == 4
    assert all(type(v) is int for v in got)
    assert got == expected, (got, expected)


def verify(rows, requests):
    assert type(rows) is tuple and type(requests) is tuple and not requests
    expected = tuple(map(reference, rows))
    output = special(rows, requests)
    assert type(output) is tuple and len(output) == len(rows)
    for row, answer, want in zip(rows, output, expected):
        assert type(row) is tuple and len(row) == 17
        assert all(type(n) is int and -(1 << 30) <= n < (1 << 30) for n in row)
        exact(compute(row), want)
        exact(compute(Indexed(row)), want)
        exact(answer, want)
    # Reordering cannot invalidate a saved reply or alter the transformation.
    reversed_output = special(rows[::-1], ())
    assert type(reversed_output) is tuple and len(reversed_output) == len(rows)
    for got, want in zip(reversed_output, reversed(expected)):
        exact(got, want)
    assert output == expected


def edges():
    # Exact ties on both sides of zero, one inch of rain and a wind speed
    # halfway between two display values. Both systems use percent humidity.
    readings = (24, -25, 25, 23, 127, 2540, 18, 1397, 2794, 24, 0, 995)
    answers = (((0, 24, -2, 3), (1, 24, 316, 325)),
               ((2, 23, 13, 254), (3, 23, 5, 100)),
               ((4, 18, 140, 279), (5, 18, 313, 625)),
               ((6, 24, 0, 100), (6, 24, 0, 100)))
    rows = []
    for measure in range(4):
        for system in range(2):
            prefix = (7, 107, 1, measure, system)
            row = prefix + readings
            want = answers[measure][system]
            exact(reference(row), want)
            exact(compute(row), want)
            missing = prefix + (0, -32768, -32768) * 4
            exact(compute(missing), (want[0], 0, 0, 0))
            rows.extend((row, missing, row))
    # The routing fields alone do not identify a particular revision.
    correction = rows[0][:6] + (-26, 24) + rows[0][8:]
    exact(compute(correction), (0, 24, -3, 2))
    rows.extend((correction, rows[0]))
    verify(tuple(rows), ())


def main():
    edges()
    first = None
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and tuple(generated) == ("ordinary", "adverse")
        assert generated == cases(seed)
        for name, payload in generated.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert 128 <= len(rows) <= 768 and len(rows) == 72 * 4
            assert {r[0] for r in rows} == set(range(72))
            assert {r[3] for r in rows} == set(range(4))
            assert {r[4] for r in rows} == {0, 1}
            if first is not None:
                assert payload != first[name]
            for i in range(0, len(rows), 4):
                group = rows[i:i + 4]
                assert all(r[0] == i // 4 for r in group)
                if name == "ordinary":
                    assert len({r[3] for r in group[:3]}) == 3
                    assert group[3][1:4] == (200 + i // 48, 3, 0)
                else:
                    assert tuple(r[2] for r in group) == (0, 1, 2, 3)
                    assert len({r[3] for r in group}) == 1
            verify(rows, requests)
        first = generated
    print("OK  2 seeds, 4 streams, 1152 generated panels and 26 edge panels")


if __name__ == "__main__":
    main()
