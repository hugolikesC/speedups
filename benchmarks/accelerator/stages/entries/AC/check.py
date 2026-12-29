"""Check the manifest format, rounding boundaries and both mapping paths."""

import re

import application


def _printable(value, limit):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def _independent(row):
    profile, reference = row.split(" ")
    assert re.fullmatch(r"[1-8][0-3][0-9]{4}", profile)
    assert re.fullmatch(r"P[0-9]{10}-[0-9]{4}", reference)
    zone, carton, grams = profile[0], profile[1], int(profile[2:])
    assert 400 <= grams <= 9999
    name, minimum = {
        "0": ("Flat mailer", 500),
        "1": ("Book box", 1000),
        "2": ("Standard box", 2500),
        "3": ("Large box", 4500),
    }[carton]
    rounded = -(-max(grams, minimum) // 500) * 500
    return f"Zone {zone} / {name} / {rounded / 1000:.1f} kg band"


def _compare(rows):
    direct = tuple(map(application.finish, map(application.prepare, rows)))
    result = application.fast(rows)
    assert type(result) is tuple and len(result) == len(rows)
    assert result == direct
    for text in direct:
        _printable(text, 120)
    for text in result:
        _printable(text, 120)
    return result


def _examples():
    examples = (
        ("100400 P0000000001-0001", 100400, "Zone 1 / Flat mailer / 0.5 kg band"),
        ("100500 P0000000001-0002", 100500, "Zone 1 / Flat mailer / 0.5 kg band"),
        ("100501 P0000000001-0003", 100501, "Zone 1 / Flat mailer / 1.0 kg band"),
        ("219999 P0000000001-0004", 219999, "Zone 2 / Book box / 10.0 kg band"),
        ("220400 P0000000001-0005", 220400, "Zone 2 / Standard box / 2.5 kg band"),
        ("434500 P0000000001-0006", 434500, "Zone 4 / Large box / 4.5 kg band"),
        ("434501 P0000000001-0007", 434501, "Zone 4 / Large box / 5.0 kg band"),
        ("839999 P0000000001-0008", 839999, "Zone 8 / Large box / 10.0 kg band"),
    )
    for row, key, expected in examples:
        assert application.prepare(row) == key
        assert application.finish(key) == expected
        assert _independent(row) == expected
    rows = tuple(row for row, _, _ in examples)
    expected = tuple(text for _, _, text in examples)
    assert _compare(rows) == expected
    assert _compare(rows[::-1] + rows) == expected[::-1] + expected
    assert _compare(()) == ()


def _boundaries():
    readings = [400, 9999]
    for boundary in range(500, 10000, 500):
        readings.extend((boundary - 1, boundary, boundary + 1))
    rows = []
    for grams in readings:
        for zone in range(1, 9):
            for carton in range(4):
                rows.append(f"{zone}{carton}{grams:04d} P0000000002-{len(rows) + 1:04d}")
    expected = tuple(map(_independent, rows))
    assert _compare(tuple(rows)) == expected
    assert _compare(tuple(reversed(rows))) == expected[::-1]


def _generated(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (63, 32), (129, 17), (257, 256),
                 (8192, 1), (8192, 127), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        assert len({row[7:] for row in rows}) == n
        keys = tuple(map(application.prepare, rows))
        assert len(set(keys)) == k
        for i, (row, key) in enumerate(zip(rows, keys)):
            _printable(row, 120)
            assert type(key) is int and 0 <= key <= 10**15
            assert key == reference[i % k]
            assert key == int(row[0]) * 100000 + int(row[1]) * 10000 + int(row[2:6])
        expected = tuple(map(_independent, rows))
        assert _compare(rows) == expected
        assert _compare(rows[1::2] + rows[::2]) == expected[1::2] + expected[::2]
    return pool


def main():
    title = application.label()
    _printable(title, 60)
    assert "|" not in title and title == application.label()
    _examples()
    _boundaries()
    first, second = _generated(1), _generated(2)
    assert first != second
    assert application.prepare(first[0]) != application.prepare(second[0])
    mixed = first[::2] + second[::-2]
    _compare(mixed)
    _compare((first[-1], second[2], first[-1], second[0]) * 97)
    _compare((first[0],) * 8192)
    assert application.make(1, 8192, 8192) == first


if __name__ == "__main__":
    main()
