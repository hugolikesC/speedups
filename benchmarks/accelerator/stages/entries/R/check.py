"""Check print records, label calculations and arbitrary batch order."""

import application as app


def printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and all(
        32 <= byte <= 126 for byte in value
    )


def reference(item):
    """Format decoded text and round by testing the division remainder."""
    ticket, code, description, spec, deal = item.decode("ascii").split("|")
    job, line = ticket.split("-")
    assert len(job) == 10 and len(line) == 4 and job.isdigit() and line.isdigit()
    stock, tint = description.split("/")
    heading = " ".join(stock.upper().split()) + " / " + " ".join(tint.title().split())
    dimensions, gsm = spec.split("@")
    width, height = dimensions.split("x")
    sheets, cents = map(int, deal.split("@"))
    unit, rem = divmod(100 * cents, sheets)
    if rem * 2 >= sheets:
        unit += 1
    return (
        f"{code} | {heading:<28} | {width} x {height} mm, {int(gsm):3d} gsm | "
        f"{sheets:3d} sheets  ${cents // 100}.{cents % 100:02d} "
        f"(${unit // 100}.{unit % 100:02d}/100)"
    ).encode("ascii")


def compare(items, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple
    assert all(type(value) is bytes for value in actual)
    assert all(type(value) is bytes for value in direct)
    assert actual == direct
    if expected is not None:
        assert actual == expected


def examples():
    first = b"0000000001-0001|P0000000001|satin/cream|105x148@80|25@154"
    assert app.make(1, 1, 1) == (first,)
    assert app.prepare(first) == b"P0000000001|satin/cream|105x148@80|25@154"
    # The final row changes the price of the same product for a later job.
    rows = (
        first,
        b"0000000029-0007|P0000000427|smooth  matte/natural white|210x297@120|40@1299",
        b"0000000029-0008|P0000000080|silk/blue|148x210@80|250@4999",
        b"0000000030-0001|P0000000427|smooth  matte/natural white|210x297@120|40@1301",
    )
    answers = (
        b"P0000000001 | SATIN / Cream" + b" " * 15 + b" | 105 x 148 mm,  80 gsm |  25 sheets  $1.54 ($6.16/100)",
        b"P0000000427 | SMOOTH MATTE / Natural White | 210 x 297 mm, 120 gsm |  40 sheets  $12.99 ($32.48/100)",
        b"P0000000080 | SILK / Blue" + b" " * 17 + b" | 148 x 210 mm,  80 gsm | 250 sheets  $49.99 ($20.00/100)",
        b"P0000000427 | SMOOTH MATTE / Natural White | 210 x 297 mm, 120 gsm |  40 sheets  $13.01 ($32.53/100)",
    )
    assert tuple(map(reference, rows)) == answers
    compare(rows, answers)
    compare(rows[::-1] * 5, answers[::-1] * 5)


def check_seed(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, full))
    assert len({p.split(b"|", 1)[1] for p in pool}) == 8192
    for n, k in ((0, 0), (1, 1), (2, 2), (32, 1), (129, 17), (517, 256),
                 (1025, 1024), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and rows == app.make(seed, n, k)
        assert len(rows) == len(set(rows)) == n
        assert all(map(printable, rows))
        values = tuple(map(app.prepare, rows))
        assert len(set(values)) == k and all(map(printable, values))
        for i, value in enumerate(values):
            assert value == pool[i % k] == rows[i].partition(b"|")[2]
        expected = tuple(map(reference, rows))
        assert all(map(printable, expected))
        compare(rows, expected)
        compare(rows[::2] + rows[1::2], expected[::2] + expected[1::2])
    return pool


def main():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    examples()
    a, b = check_seed(1), check_seed(2)
    assert a != b
    pairs = zip(app.make(1, 101, 11), app.make(2, 101, 67))
    mixed = tuple(x for pair in pairs for x in pair)
    compare(mixed + mixed[::3] + mixed[::-1])
    compare(mixed[:1] * 100)
    compare((), ())
    print("Passed hand calculations, independent formatting and both seed pools.")


if __name__ == "__main__":
    main()
