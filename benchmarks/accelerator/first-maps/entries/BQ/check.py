"""Check the timetable generator and both sign formatters."""

import application


def reference(item):
    # Parse named fields independently of the byte substitutions.
    clock, route, destination, platform = item.decode("ascii").split(";")
    hour, minute = map(int, clock.split("."))
    assert 0 <= hour <= 23 and 0 <= minute < 60
    assert len(route) == 2 and 1 <= int(route) <= 64
    assert platform[0] in "ABCDEFGH" and platform[1] in "12345678"
    root, kind = destination.split("_")
    assert root.isalpha() and kind.isalpha()
    short = {"Station": "STN", "Square": "SQ"}.get(kind, kind.upper())
    sign = f"{hour:02d}:{minute:02d} {int(route):02d} {root.upper()} {short} {platform}"
    return sign.encode("ascii")


def check_batch(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(row) is bytes and 1 <= len(row) <= 24 for row in actual)
    assert actual == expected


def generate(seed, n):
    rows = application.unique(seed, n)
    assert type(rows) is tuple and len(rows) == n
    assert rows == application.unique(seed, n)
    assert len(set(rows)) == n
    departures = set()
    for item in rows:
        assert type(item) is bytes and 1 <= len(item) <= 96
        assert all(32 <= b <= 126 for b in item)
        departures.add(tuple(item.split(b";", 2)[:2]))
        row = application.convert(item)
        assert type(row) is bytes and row == reference(item)
    assert len(departures) == n
    check_batch(rows)
    return rows


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    examples = (
        (b"04.30;01;Ash_Station;A1", b"04:30 01 ASH STN A1"),
        (b"04.31;02;Birch_Square;A2", b"04:31 02 BIRCH SQ A2"),
        (b"17.25;09;Willow_Wharf;C7", b"17:25 09 WILLOW WHARF C7"),
        (b"23.40;64;Linden_Grove;H8", b"23:40 64 LINDEN GROVE H8"),
    )
    for item, expected in examples:
        assert reference(item) == application.convert(item) == expected
    assert application.fast(tuple(item for item, _ in examples)) == tuple(
        expected for _, expected in examples)

    for n in (0, 1, 2, 3, 17, 63, 64, 65, 257, 8192):
        a, b = generate(1, n), generate(2, n)
        if n:
            assert a != b
        check_batch(a[::-1])
        check_batch(b[1::2] + b[::2])
        check_batch(a[::2] + b[1::2])

    check_batch((a[0],) * 8192)
    check_batch((a[0], b[1], a[0], b[2], a[3]) * 1200)
    check_batch(tuple(bytes(bytearray(item)) for item in (a[:8] + b[:8]) * 32))
    # Both a misleadingly uniform sample and a misleadingly varied sample.
    check_batch((a[0],) * 32 + b + (a[0],) * 32)
    check_batch(a[:32] + (b[0],) * 500 + a[-32:])
    check_batch(a + b[::-1])
    print("Transit sign checks passed.")


if __name__ == "__main__":
    main()
