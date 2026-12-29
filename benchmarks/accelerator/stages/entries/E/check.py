"""Check ticket generation, independent arithmetic and arbitrary job order."""

from fractions import Fraction

import application as app


def plain(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def oracle(value):
    """Work in rational millimetres with explicit unit definitions."""
    amount, unit = value.split(" ")
    key = unit.removesuffix(".").lower()
    mm = Fraction(amount) * MM[key]
    tenths = int(mm * 10 + Fraction(1, 2))
    ticks = int(mm * 16 / MM["in"] + Fraction(1, 2))
    feet = ticks // 192
    inches = ticks // 16 % 12
    extra = Fraction(ticks % 16, 16)
    parts = []
    if inches or not extra:
        parts.append(str(inches))
    if extra:
        parts.append(str(extra))
    return f"{tenths // 10}.{tenths % 10} mm / {feet} ft {' '.join(parts)} in"


MM = {}
for names, length in (
    ("mm millimetre millimetres millimeter millimeters", 1),
    ("cm centimetre centimetres centimeter centimeters", 10),
    ("m metre metres meter meters", 1000),
    ("in inch inches", Fraction("25.4")),
    ("ft foot feet", Fraction("304.8")),
    ("yd yard yards", Fraction("914.4")),
):
    MM.update(dict.fromkeys(names.split(), length))


def compare(tickets, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, tickets)))
    if expected is not None:
        assert direct == expected
    for line in direct:
        plain(line)
    result = app.fast(tickets)
    assert type(result) is tuple and result == direct
    for line in result:
        plain(line)


def custom(values, expected=None):
    tickets = tuple(f"R0000000001{i:04d} {v}" for i, v in enumerate(values, 1))
    assert tuple(map(app.prepare, tickets)) == values
    if expected is None:
        expected = tuple(map(oracle, values))
    compare(tickets, expected)
    compare(tickets[::-1] + tickets, expected[::-1] + expected)


def main():
    name = app.label()
    plain(name)
    assert len(name) <= 60 and "|" not in name
    examples = (
        ("2.54 cm", "25.4 mm / 0 ft 1 in"),
        ("1.00 M.", "1000.0 mm / 3 ft 3 3/8 in"),
        ("11.99 IN.", "304.5 mm / 1 ft 0 in"),
        ("0.50 yards", "457.2 mm / 1 ft 6 in"),
        ("0.25 IN.", "6.4 mm / 0 ft 1/4 in"),
        ("0.10 FT.", "30.5 mm / 0 ft 1 3/16 in"),
        ("57.15 mm", "57.2 mm / 0 ft 2 1/4 in"),
        ("0.79 mm", "0.8 mm / 0 ft 0 in"),
        ("0.80 mm", "0.8 mm / 0 ft 1/16 in"),
        ("0.00 mm", "0.0 mm / 0 ft 0 in"),
    )
    custom(*zip(*examples))
    custom(tuple(f"{q // 100}.{q % 100:02d} in" for q in range(1200)))
    custom(tuple(f"999999.99 {unit.swapcase()}." for unit in MM))
    pools = []
    for seed in (1, 2):
        pool = app.make(seed, 8192, 8192)
        pools.append(pool)
        basis = tuple(map(app.prepare, pool))
        reference = tuple(map(oracle, basis))
        for n, k in ((8192, 8192), (8192, 127), (8011, 7901), (129, 17),
                     (129, 6), (32, 1), (7, 5), (1, 1), (0, 0)):
            tickets = app.make(seed, n, k)
            assert type(tickets) is tuple and len(tickets) == len(set(tickets)) == n
            assert tickets == app.make(seed, n, k)
            values = tuple(map(app.prepare, tickets))
            assert len(set(values)) == k
            for i, (ticket, value) in enumerate(zip(tickets, values)):
                plain(ticket)
                plain(value)
                assert ticket == f"R{seed:010d}{i + 1:04d} {basis[i % k]}"
                assert value == basis[i % k]
            compare(tickets, tuple(reference[i % k] for i in range(n)))
            compare(tickets[1::2] + tickets[::2])
            compare(tickets[::-1])
    left, right = pools
    assert left != right and app.prepare(left[0]) != app.prepare(right[0])
    mixed = left[::37] + right[::19] + left[::37] + right[17:67] * 3
    compare(mixed)
    compare(mixed[::-1])
    compare((left[-1],) * 99)
    compare(())
    print("PASS: worked labels, rational reference, both pools and mixed jobs")


if __name__ == "__main__":
    main()
