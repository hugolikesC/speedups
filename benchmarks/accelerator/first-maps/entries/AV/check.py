"""Verify the input format, the catalog fields and exact ordered output."""

from itertools import permutations

from application import convert, fast, label, unique


def expected(item):
    product, units = item.decode("ascii").split(":")
    family, serial, color = product.split("-")
    assert family.isalpha() and color.isalpha() and len(color) == 2
    assert len(serial) == 6 and serial.isdecimal()
    assert units == str(int(units)) and 0 <= int(units) <= 1200
    row = f"{family.upper()}{serial}{color.upper()},{int(units)}"
    return row.encode("ascii")


def verify(items):
    answers = tuple(expected(item) for item in items)
    direct = tuple(map(convert, items))
    result = fast(items)
    assert type(result) is tuple
    for batch in (direct, result):
        assert all(type(row) is bytes and len(row) <= 128 for row in batch)
        assert batch == answers


def generated(seed, n):
    items = unique(seed, n)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert items == unique(seed, n)
    assert all(type(item) is bytes and 1 <= len(item) <= 96 and
               all(32 <= c <= 126 for c in item) for item in items)
    verify(items)
    return items


def main():
    title = label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    manual = (
        (b"Box-000097-BL:606", b"BOX000097BL,606"),
        (b"Crate-000194-wh:11", b"CRATE000194WH,11"),
        (b"bin-000000-Gy:0", b"BIN000000GY,0"),
        (b"tray-999999-Rd:1200", b"TRAY999999RD,1200"),
    )
    for item, answer in manual:
        assert expected(item) == convert(item) == answer
    for order in permutations(item for item, _ in manual):
        verify(order)

    for seed in (1, 2):
        for n in (0, 1, 2, 3, 4, 31, 127, 128):
            generated(seed, n)
    a, b = generated(1, 8192), generated(2, 8192)
    assert a[0] == manual[0][0] and b[0] == manual[1][0]
    assert unique(1, 31) == a[:31] and unique(2, 31) == b[:31]
    verify(a[::-1])
    verify(b[1::2] + b[::2])
    mixed = a[:4] + b[1:6] + a[:4]
    verify(mixed)
    verify(mixed * 100)
    verify(a[:1] * 8192)
    verify(a[:1] * 32 + b[32:])
    verify(b[:32] + a[:1] * 256 + b[:1])
    print("Warehouse catalog checks passed")


if __name__ == "__main__":
    main()
