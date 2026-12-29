"""Check manifest generation and proof labels against decimal unit conversion."""

from decimal import Decimal, ROUND_HALF_UP

import application


def printable(value, kind, limit=120):
    assert type(value) is kind and 1 <= len(value) <= limit
    text = value.decode("ascii") if kind is bytes else value
    assert text.isascii() and text.isprintable()


def millimetres(pixels):
    length = Decimal(pixels) * Decimal("25.4") / 300
    return length.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def oracle(row):
    name, ticket = row.split("|")
    assert name
    dimensions, rotation = ticket.split("@")
    degrees = int(rotation)
    assert degrees in (0, 90, 180, 270)
    axes = [int(part) for part in dimensions.split("x")]
    assert len(axes) == 2 and min(axes) > 0
    if (degrees // 90) % 2:
        axes.reverse()
    w, h = axes
    shape = "square"
    if w != h:
        shape = "portrait" if w < h else "landscape"
    return (f"{degrees} deg CW, {shape} at 300 ppi, "
            f"W {w} px ({millimetres(w)} mm), H {h} px ({millimetres(h)} mm)")


def batch(rows):
    direct = tuple(map(application.finish, map(application.prepare, rows)))
    result = application.fast(rows)
    assert type(result) is tuple and len(result) == len(rows)
    assert result == direct
    for actual, expected in zip(result, direct):
        printable(actual, str)
        printable(expected, str)


def examples():
    cases = (
        ("plate.tif|1800x1200@90", b"1800x1200@90",
         "90 deg CW, portrait at 300 ppi, W 1200 px (101.6 mm), H 1800 px (152.4 mm)"),
        ("scan.tif|300x300@180", b"300x300@180",
         "180 deg CW, square at 300 ppi, W 300 px (25.4 mm), H 300 px (25.4 mm)"),
        ("crop.tif|225x75@0", b"225x75@0",
         "0 deg CW, landscape at 300 ppi, W 225 px (19.1 mm), H 75 px (6.4 mm)"),
        ("sheet.tif|1200x1800@270", b"1200x1800@270",
         "270 deg CW, landscape at 300 ppi, W 1800 px (152.4 mm), H 1200 px (101.6 mm)"),
        ("detail.tif|303x304@270", b"303x304@270",
         "270 deg CW, landscape at 300 ppi, W 304 px (25.7 mm), H 303 px (25.7 mm)"),
        ("roll0000000001-frame0001.tif|656x496@90", b"656x496@90",
         "90 deg CW, portrait at 300 ppi, W 496 px (42.0 mm), H 656 px (55.5 mm)"),
    )
    rows = tuple(row for row, _, _ in cases)
    assert application.make(1, 1, 1) == rows[-1:]
    for row, ticket, answer in cases:
        assert application.prepare(row) == ticket
        assert application.finish(ticket) == answer == oracle(row)
    assert application.fast(rows) == tuple(answer for _, _, answer in cases)
    batch(rows[::-1] + rows + ("other.tif|1800x1200@90",) + rows[:1] * 9)


def varied_crops():
    # The same scan can appear with multiple requested rotations. Other
    # scans below share no dimensions at all, even across the two axes.
    turns = tuple(f"scan.tif|1440x960@{deg}" for deg in (270, 90, 0, 180))
    unique_sides = tuple(f"tile{i}.tif|{1451+i}x{911-i}@90" for i in range(127))
    rows = turns + unique_sides + turns[::-1]
    batch(rows)
    assert application.fast(rows) == tuple(map(oracle, rows))


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    tickets = tuple(row.split("|")[1].encode("ascii") for row in pool)
    assert len(set(tickets)) == 8192
    for row, ticket in zip(pool, tickets):
        assert application.finish(ticket) == oracle(row)
    for n, k in ((0, 0), (1, 1), (5, 3), (32, 1), (129, 17), (257, 256),
                 (513, 257), (4097, 4096), (8192, 127), (8192, 8191), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        assert len({row.partition("|")[0] for row in rows}) == n
        prepared = tuple(map(application.prepare, rows))
        assert len(set(prepared)) == k
        for i, (row, ticket) in enumerate(zip(rows, prepared)):
            printable(row, str)
            printable(ticket, bytes)
            assert ticket == tickets[i % k] == row.split("|")[1].encode("ascii")
        batch(rows)
        batch(rows[1::2] + rows[::2])
    return pool


def main():
    title = application.label()
    printable(title, str, 60)
    assert "|" not in title
    examples()
    varied_crops()
    first = generated(1)
    second = generated(2)
    assert first != second and application.prepare(first[0]) != application.prepare(second[0])
    mixed = tuple(row for pair in zip(first[::3], second[::-3]) for row in pair)
    batch(mixed + mixed[::29] + mixed[:1] * 63)
    batch(first[::-1])
    batch(second[:1] * 8192)
    batch(())
    print("PASS generated tickets, decimal labels, mixed seeds and reordered repeats")


if __name__ == "__main__":
    main()
