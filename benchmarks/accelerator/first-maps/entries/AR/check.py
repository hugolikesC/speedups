"""Check cue synthesis, lightness conversion and order across batch sizes."""

from fractions import Fraction

import application


def channel(c):
    lightness = Fraction(100 * c, 255)
    if lightness <= 8:
        luminance = lightness * Fraction(27, 24389)
    else:
        luminance = ((lightness + 16) / 116) ** 3
    return int(255 * luminance + Fraction(1, 2))


def check(items, table):
    expected = tuple(int.from_bytes(bytes.fromhex(cue).translate(table), "big") for cue in items)
    ordinary = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple
    assert ordinary == expected == result
    for values in (ordinary, result):
        assert all(type(x) is int and 0 <= x < 2**32 for x in values)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60 and "|" not in title
    assert title.isascii() and title.isprintable()
    table = bytes(map(channel, range(256)))
    examples = (
        ("00000000", 0),
        ("FFFFFFFF", 4294967295),
        ("FF000000", 0xFF000000),
        ("000514FF", 0x000102FF),
        ("04051517", 0x00010203),
        ("336699CC", 0x081D4891),
    )
    for cue, expected in examples:
        assert application.convert(cue) == expected
        assert application.fast((cue,)) == (expected,)
    check(tuple(cue for cue, _ in examples), table)
    # Cover every input level in every byte position on the bulk path.
    check(tuple(f"{i:02X}" * 4 for i in range(256)), table)

    streams = []
    for seed in (1, 2):
        for n in (0, 1, 2, 21, 63, 64, 65, 333, 8192):
            values = application.unique(seed, n)
            assert type(values) is tuple and len(values) == len(set(values)) == n
            assert values == application.unique(seed, n)
            assert all(type(cue) is str and len(cue) == 8 and
                       all(c in "0123456789ABCDEF" for c in cue) for cue in values)
            check(values, table)
        streams.append(values)
    first, second = streams
    assert first != second
    check(first[::-1], table)
    check(second[1::2] + second[::2], table)
    check(first[::3] + second[::-2] + first[:20], table)
    check((first[0],) * 8192, table)
    check((first[0], second[0], first[0]), table)
    check(second[:5] * 500, table)
    check(first[:8] * 8 + second[:500], table)
    check(first[:64] + second[:3] * 70 + first[:1], table)
    print("Passed hand cases, full channel sweep, both seeds and mixed batches")


if __name__ == "__main__":
    main()
