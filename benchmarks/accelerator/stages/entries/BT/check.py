"""Exercise category generation and both paths against an independent formatter."""

from decimal import Decimal
import re

import application as app


def printable(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert value.decode("ascii").isprintable()


def reference(row):
    profile, coating, size, sku = row.decode("ascii").split("/")
    assert sku

    def name(field):
        tokens = re.findall(r"[A-Za-z0-9]+|&", field)
        return "-".join("and" if word == "&" else word.lower() for word in tokens)

    match = re.fullmatch(r" *(\d+) *[xX] *(\d+) +(cm|in) *", size, re.IGNORECASE)
    assert match
    width, height, unit = match.groups()
    factor = {"cm": Decimal("10"), "in": Decimal("25.4")}[unit.lower()]
    w, h = Decimal(width) * factor, Decimal(height) * factor
    return f"{name(profile)}/{name(coating)}/{w:.1f}x{h:.1f}-mm".encode("ascii")


def compare(rows):
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    result = app.fast(rows)
    assert type(result) is tuple and result == direct
    for expected, actual in zip(direct, result):
        printable(expected)
        printable(actual)
    return result


def examples():
    cases = (
        (b"Desk & Wall/Blue-Grey/8 x 10 in/SKU-Q71",
         b"desk-and-wall/blue-grey/203.2x254.0-mm"),
        (b"Desk & Wall/Blue-Grey/8 x 10 cm/R22",
         b"desk-and-wall/blue-grey/80.0x100.0-mm"),
        (b"Box--Edge/ Sage   Green /40X30 CM/X2",
         b"box-edge/sage-green/400.0x300.0-mm"),
        (b"A&B/White-Wash/5x7 in/LOT-5",
         b"a-and-b/white-wash/127.0x177.8-mm"),
        (b"Shadow Box/Black & Gold/8 x 10 in/SKU-72",
         b"shadow-box/black-and-gold/203.2x254.0-mm"),
        (b"Desk and Wall/BLUE   GREY/8X10 IN/A7",
         b"desk-and-wall/blue-grey/203.2x254.0-mm"),
    )
    rows, answers = zip(*cases)
    assert app.prepare(rows[0]) == b"Desk & Wall/Blue-Grey/8 x 10 in"
    assert tuple(map(reference, rows)) == answers
    assert compare(rows) == answers
    assert compare(rows[::-1] + rows) == answers[::-1] + answers
    assert compare((rows[3],) * 41) == (answers[3],) * 41
    assert compare(()) == ()
    # A custom order list with no repeated prefixes or dimensions.
    custom = tuple(b"Model %d/Soft White/%d x %d cm/P%d" % (i, i + 10, i + 5, i)
                   for i in range(80))
    assert compare(custom) == tuple(map(reference, custom))


def generated(seed):
    full = app.make(seed, 8192, 8192)
    basis = tuple(map(app.prepare, full))
    expected = tuple(map(reference, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (1025, 3), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == app.make(seed, n, k)
        categories = tuple(map(app.prepare, rows))
        assert len(set(categories)) == k
        assert categories == tuple(basis[i % k] for i in range(n))
        for row, category in zip(rows, categories):
            printable(row)
            printable(category)
            assert category == row.rsplit(b"/", 1)[0]
        answers = compare(rows)
        assert answers == tuple(expected[i % k] for i in range(n))
        assert compare(rows[1::2] + rows[::2]) == answers[1::2] + answers[::2]
    return full


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    examples()
    first = generated(1)
    second = generated(2)
    assert first != second and app.prepare(first[0]) != app.prepare(second[0])
    mixed = first[::9] + second[::-7] + first[::9] + app.make(2, 257, 5)
    kept = compare(mixed)
    assert compare(mixed[::-1]) == kept[::-1]
    assert kept == tuple(map(reference, mixed))
    print("Category checks passed")


if __name__ == "__main__":
    main()
