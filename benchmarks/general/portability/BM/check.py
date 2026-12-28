"""Check the complete quotation stream against an independent selection rule."""

from itertools import product

from workload import cases, compute, special


class Indexed:
    __iter__ = None
    __hash__ = None

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 19
        return self.fields[i]


def reference(row):
    n, service, priority = row[:3]
    candidates = []
    for seller, offer in enumerate((row[3:11], row[11:]), 1):
        qty, regular, threshold, bulk, pickup, lead, mail, express = offer
        charge = n * (regular, bulk)[int(n >= threshold)]
        choices = ((pickup, 0), (lead + 3, mail if charge < 7500 else 0),
                   (lead + 1, express))
        days, fee = choices[service]
        if n <= qty and min(days, fee) >= 0:
            candidates.append((seller, charge, fee, charge + fee, days))
    if not candidates:
        return (0, 0, 0, 0, -1)
    order = (4, 3, 0) if priority else (3, 4, 0)
    return min(candidates, key=lambda candidate: tuple(candidate[i] for i in order))


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, e in zip(actual, expected):
        assert type(a) is tuple and len(a) == 5 and all(type(x) is int for x in a)
        assert a == e, (a, e)


def verify(rows):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 19
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
    expected = tuple(map(reference, rows))
    same(tuple(map(compute, rows)), expected)
    same(tuple(compute(Indexed(row)) for row in rows), expected)
    saved = special(rows, ())
    same(saved, expected)
    same(special(rows[::-1], ()), expected[::-1])
    same(saved, expected)


def main():
    first = cases(1)
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        for key, pair in samples.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and requests == ()
            assert seed == 1 or rows != first[key][0]
            assert {r[1:3] for r in rows} == set(product(range(3), range(2)))
            verify(rows)
        assert samples == cases(seed)

    cheap = (5, 3000, 3, 2500, 0, 4, 500, 900)
    quick = (4, 3200, 3, 2600, 1, 0, 750, 850)
    out = (0, 1000, 3, 900, 2, 0, 500, 600)
    limited = (1, 7499, 5, 6000, -1, 0, 99, -1)
    offers = (cheap, quick, out, limited, (5, 3100, 3, 2400, 2, 0, 400, 700),
              (3, 2700, 2, 2500, 0, 4, 600, 1200))
    verify(tuple((n, m, p) + a + b for n, m, p, a, b in
                 product((1, 3, 5), range(3), range(2), offers, offers)))
    assert compute((1, 1, 0) + cheap + quick) == (1, 3000, 500, 3500, 7)
    assert compute((1, 1, 1) + cheap + quick) == (2, 3200, 750, 3950, 3)
    assert compute((3, 1, 0) + cheap + out) == (1, 7500, 0, 7500, 7)
    assert compute((1, 1, 0) + limited + out) == (1, 7499, 99, 7598, 3)
    assert compute((1, 2, 0) + limited + out) == (0, 0, 0, 0, -1)
    assert compute((5, 0, 1) + cheap + cheap) == (1, 12500, 0, 12500, 0)
    print("Both streams on both seeds and 648 offer combinations passed.")


if __name__ == "__main__":
    main()
