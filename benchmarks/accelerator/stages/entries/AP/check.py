"""Check canonical swatches, batch shape, palette boundaries and ties."""

import application as app


def compare(rows):
    expected = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple and actual == expected
    for batch in (expected, actual):
        assert all(type(x) is int and 16 <= x <= 255 for x in batch)
    return actual


def examples():
    # Exact cube and gray colors, then ties within and between the two sets.
    pairs = ((b"000000", 16), (b"ffffff", 231), (b"fF0000", 196),
             (b"00ff00", 46), (b"0000FF", 21), (b"5f87Af", 67),
             (b"080808", 232), (b"808080", 244), (b"eEeEeE", 255),
             (b"730000", 52), (b"740000", 88), (b"0D0D0D", 232),
             (b"040404", 16), (b"050505", 232))
    rows = tuple(b"panel 02 tile %04d fill #" % i + code
                 for i, (code, _) in enumerate(pairs, 1))
    assert app.prepare(rows[5]) == "5F87AF"
    assert compare(rows) == tuple(slot for _, slot in pairs)
    assert compare(()) == ()
    assert compare((rows[5],) * 50) == (67,) * 50


def distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def palette_checks():
    levels = (0, 95, 135, 175, 215, 255)
    cube = tuple((r, g, b) for r in levels for g in levels for b in levels)
    ramp = tuple((v, v, v) for v in range(8, 239, 10))
    palette = cube + ramp

    # Check each packed contribution against a direct distance minimum.
    red, green, blue, grays = app._tables()
    for table, weight, base in ((red, 36, 16), (green, 6, 0), (blue, 1, 0)):
        assert len(table) == 256
        for x, packed in enumerate(table):
            loss, digit = min(((x - v) ** 2, i) for i, v in enumerate(levels))
            assert packed == 256 * (x * x - loss) - base - weight * digit

    assert len(grays) == 766
    probes = list(palette)
    for total, packed in enumerate(grays):
        v, rem = divmod(total, 3)
        rgb = (v, v + int(rem >= 1), v + int(rem == 2))
        norm = sum(x * x for x in rgb)
        loss, slot = min((distance(rgb, target), i) for i, target in enumerate(ramp, 232))
        assert packed == 256 * (norm - loss) - slot
        probes.append(rgb)

    # Exercise all channel values and the neighborhoods of cube midpoints.
    for v in range(256):
        probes.extend(((v, 255, 0), (0, v, 255), (255, 0, v)))
    for v in (47, 48, 115, 116, 155, 156, 195, 196, 235, 236):
        probes.extend((v - d, v, v + d) for d in (1, 3, 9, 19))

    rows = tuple(b"panel 03 tile %04d fill #%02x%02x%02x" % (i, *rgb)
                 for i, rgb in enumerate(probes, 1))
    # The oracle searches all available colors and breaks ties by index.
    expected = tuple(min((distance(rgb, target), i)
                         for i, target in enumerate(palette, 16))[1] for rgb in probes)
    assert compare(rows) == expected
    assert compare(rows[::-1]) == expected[::-1]


def generated(seed, n, k):
    rows = app.make(seed, n, k)
    assert type(rows) is tuple and len(rows) == len(set(rows)) == n
    assert rows == app.make(seed, n, k)
    assert all(type(x) is bytes and 1 <= len(x) <= 120
               and all(32 <= byte <= 126 for byte in x) for x in rows)
    prepared = tuple(map(app.prepare, rows))
    assert len(set(prepared)) == k
    assert all(type(x) is str and len(x) == 6 and
               all(c in "0123456789ABCDEF" for c in x) for x in prepared)
    pool = tuple(map(app.prepare, app.make(seed, k, k)))
    assert all(x == pool[i % k] for i, x in enumerate(prepared))
    answers = compare(rows)
    alternate = rows[1::2][::-1] + rows[::2]
    assert compare(alternate) == answers[1::2][::-1] + answers[::2]
    return rows


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    examples()
    palette_checks()
    for n, k in ((0, 0), (1, 1), (32, 1), (39, 39), (40, 40), (87, 40),
                 (129, 17), (517, 256), (8192, 127), (8192, 8192)):
        first = generated(1, n, k)
        second = generated(2, n, k)
        if n:
            assert first != second
        mixed = first[:69] + second[-71:][::-1] + first[:5] * 3
        compare(mixed)
        compare(mixed[::-1])


if __name__ == "__main__":
    main()
