"""Differential checks using exact lengths in inches as an independent model."""

from fractions import Fraction
from math import ceil

import application


def reference(item):
    trim, rest = item.split(" + ")
    margin, density = rest.split(" @ ")
    w, right = trim.split(" x ")
    h, unit = right.split()
    amount, bleed_unit = margin.split()
    dpi = int(density.removesuffix(" dpi"))

    def inches(token, u):
        divisors = {"mm": Fraction("25.4"), "pt": 72, "in": 1}
        return Fraction(token) / divisors[u]

    extra = 2 * inches(amount, bleed_unit)
    return ceil((inches(w, unit) + extra) * dpi) * ceil((inches(h, unit) + extra) * dpi)


def compare(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    assert all(type(x) is int and 0 < x < 2**62 for x in expected)
    assert all(type(x) is int for x in result)
    for i in range(0, len(items), max(1, len(items) // 128)):
        assert expected[i] == reference(items[i])


def hand_checks():
    # A 2 by 1 inch label with 1/8 inch on each edge needs 675 by 375 dots.
    answers = (
        ("2.000 x 1.000 in + 0.125 in @ 300 dpi", 253125),
        ("1.000 x 2.000 in + 0.125 in @ 300 dpi", 253125),
        ("1.000 x 1.000 in + 6.000 pt @ 300 dpi", 122500),
        ("1.000 x 1.000 in + 6.000 pt @ 600 dpi", 490000),
        ("85.000 x 54.000 mm + 3.000 mm @ 300 dpi", 762175),
        ("25.400 x 25.401 mm + 0.000 mm @ 300 dpi", 90300),
        ("216.000 x 144.000 pt + 6.000 pt @ 72 dpi", 35568),
        ("72.000 x 72.000 pt + 0.000 mm @ 300 dpi", 90000),
    )
    items, values = zip(*answers)
    assert tuple(map(reference, items)) == values
    assert tuple(map(application.convert, items)) == values
    assert application.fast(items) == values
    compare(items[::-1] + items[::2])


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand_checks()
    compare(())
    collections = []
    for seed in (1, 2):
        full = application.unique(seed, 8192)
        assert type(full) is tuple and len(full) == len(set(full)) == 8192
        assert full == application.unique(seed, 8192)
        assert all(type(s) is str and s.isascii() and s.isprintable()
                   and 1 <= len(s) <= 96 for s in full)
        compare(full)
        for n in (0, 1, 2, 13, 127, 513):
            sample = application.unique(seed, n)
            assert type(sample) is tuple and sample == full[:n]
            compare(sample)
            compare(sample[1::2] + sample[::2][::-1])
            compare(sample * 3 + sample[:5])
        collections.append(full)
    a, b = collections
    assert a != b
    mixed = a[::97] + b[::-71] + a[:10] * 4 + b[:1] * 17
    compare(mixed)
    compare(mixed[::-1])
    compare(b[:1] * 8192)


if __name__ == "__main__":
    main()
