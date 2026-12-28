"""Check marker placement with exact rational seconds."""

from fractions import Fraction
from math import floor

import application


def oracle(item):
    stamp, source, project, shift = item.split(" ")
    h, m, seconds = stamp.split(":")
    time = 3600 * int(h) + 60 * int(m) + Fraction(seconds)
    time += Fraction(int(shift), int(source))
    return floor(time * int(project) + Fraction(1, 2))


def compare(items, expected=None):
    if expected is None:
        expected = tuple(map(oracle, items))
    direct = tuple(map(application.convert, items))
    result = application.fast(items)
    for values in (direct, result):
        assert type(values) is tuple and len(values) == len(items)
        assert all(type(x) is int and abs(x) < 2**62 for x in values)
        assert values == expected


def hand():
    examples = (
        ("00:00:00.000 96000 48000 +1", 1),
        ("00:00:00.000 96000 48000 -1", 0),
        ("00:00:00.000 96000 48000 -3", -1),
        ("00:00:00.001 48000 44100 +7", 51),
        ("00:00:00.001 48000 48000 +7", 55),
        ("00:00:00.001 32000 44100 +7", 54),
        ("00:00:00.009 48000 44100 +5", 401),
        ("00:00:00.001 48000 44100 -55", -6),
        ("00:01:02.500 32000 44100 -16000", 2734200),
        ("01:00:00.000 44100 48000 -441", 172799520),
        ("23:59:59.999 96000 96000 +96", 8294400000),
    )
    rows, expected = zip(*examples)
    assert tuple(map(oracle, rows)) == expected
    compare(rows, expected)
    compare(())
    compare((rows[0],))
    compare((rows[1],) * 100)
    compare(rows[::-1] + rows + rows[::2])


def generated(seed):
    full = application.unique(seed, 8192)
    assert type(full) is tuple and len(full) == len(set(full)) == 8192
    assert all(type(s) is str and 1 <= len(s) <= 96 and s.isascii() and s.isprintable()
               for s in full)
    expected = tuple(map(oracle, full))
    for n in (0, 1, 7, 19, 127, 1024, 8192):
        rows = application.unique(seed, n)
        assert type(rows) is tuple and rows == full[:n]
        assert rows == application.unique(seed, n)
        compare(rows, expected[:n])
    compare(full[::2] + full[1::2], expected[::2] + expected[1::2])
    return full


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand()
    first, second = generated(1), generated(2)
    assert first != second
    mixed = tuple(s for pair in zip(first[::13], second[::-13]) for s in pair)
    compare(mixed + mixed[::4] + mixed[::-2])
    # Vary the fractional part on both sides of the sync point at all rates.
    compare(tuple(f"00:00:00.{ms:03d} {source} {project} {offset:+d}"
                  for source in (32000, 44100, 48000, 88200, 96000)
                  for project in (44100, 48000, 96000)
                  for ms in (0, 1, 5, 9, 999)
                  for offset in (-99, -7, -1, 0, 1, 7, 99)))


if __name__ == "__main__":
    main()
