"""Independent arithmetic and input checks for the tile preview."""

import re

import application


def _expected(item):
    color = int(item.split()[-1], 16)
    red, green, blue = color >> 16, (color >> 8) & 255, color & 255
    level, remainder = divmod(77 * red + 150 * green + 29 * blue, 256)
    return level + int(remainder >= 128)


def _check(items, expected=None):
    if expected is None:
        expected = tuple(map(_expected, items))
    direct = tuple(map(application.finish, map(application.prepare, items)))
    bulk = application.fast(items)
    for reply in (direct, bulk):
        assert type(reply) is tuple and reply == expected
        assert all(type(x) is int and 0 <= x <= 255 for x in reply)


def _examples():
    rows = ("01 02 FF0000", "A0 07 00FF00", "FF 80 0000FF",
            "11 AA FFFFFF", "10 BB 000000", "99 00 123456",
            "FF FF 7F0000", "00 00 800000", "FE 02 FF0000")
    assert application.prepare(rows[0]) == "FF0000"
    _check(rows, (77, 149, 29, 255, 0, 46, 38, 39, 77))
    _check((), ())
    _check((rows[3], rows[4]) * 4097, (255, 0) * 4097)
    ramp = tuple(f"{i:02X} FF {i:02X}{i:02X}{i:02X}" for i in range(256))
    _check(ramp, tuple(range(256)))
    # The odd red coefficient visits every possible rounding remainder.
    _check(tuple(f"FF {i:02X} {i:02X}0000" for i in range(256)))


def main():
    name = application.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    _examples()
    record = re.compile(r"[0-9A-F]{2} [0-9A-F]{2} [0-9A-F]{6}")
    samples = []
    for seed in (1, 2):
        pool = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                     (8192, 127), (8192, 8191), (8192, 8192)):
            rows = application.make(seed, n, k)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.make(seed, n, k)
            assert all(type(s) is str and record.fullmatch(s) for s in rows)
            assert len({row[:5] for row in rows}) == n
            colors = tuple(map(application.prepare, rows))
            assert len(set(colors)) == k
            for i, color in enumerate(colors):
                assert type(color) is str and color == rows[i].split()[2]
                assert color == pool[i % k]
            _check(rows)
            _check(rows[1::2] + rows[::2][::-1])
        samples.append(application.make(seed, 129, 17))
    first, second = samples
    assert first != second
    mixed = tuple(x for pair in zip(first, second[::-1]) for x in pair)
    _check(mixed + first + mixed[::-1])
    _check((second[0],) * 129)
    _check(first)


if __name__ == "__main__":
    main()
