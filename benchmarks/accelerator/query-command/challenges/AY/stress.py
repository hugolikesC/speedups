"""Savings from alternative packaging suppliers, in microdollars."""

SOURCE = "sum((rate[1] + rate[2] - bid[1] - bid[2]) * rate[3] * pack[0] * pack[1] * pack[2] * pack[3] for rate in tariffs for bid in offers if bid[0] != rate[0] for pack in loads if pack[0] < bid[3])"


def _row(supplier, total, material, count_or_limit):
    return supplier, material, total - material, count_or_limit


def _case(label, tariffs, offers, loads, expected):
    data = {"tariffs": tariffs, "offers": offers, "loads": loads}
    return label, SOURCE, data, expected


def cases():
    # For a standard load, one block of accounts and one price step
    # contribute 2**29 * 2**17 * 2**16 = 2**62 microdollars.
    price = 524288
    step = 65536
    accounts = 131072
    standard = (4096, 1024, 32, 4)
    half = (2048, 1024, 32, 4)
    heavy = (4096, 1024, 64, 8)
    single = (1, 1, 1, 1)
    block = 2**62

    home = _row(11, price, 320000, accounts)
    discount = _row(29, price - step, 120000, 4097)
    premium = _row(37, price + step, 290000, 4097)
    empty = _case("empty-loads", (home,), (discount,), (), 0)

    # A large subtotal for the current supplier must disappear entirely.
    retained = _row(11, price - 2 * step, 110000, 4097)
    excluded = _case("same-supplier", (home,) * 16, (retained,) * 16, (heavy,), 0)

    # Both tariffs have the same total. The bid capped at exactly 4096
    # cartons is ineligible, leaving one price increase for each tariff.
    floor = _case(
        "signed-minimum",
        (home, _row(11, price, 160000, accounts)),
        (_row(43, price - step, 310000, 4096), premium, retained),
        (standard,),
        -2 * block,
    )

    # A higher current price goes with a lower bid from the same firm.
    # Each of the two cross-supplier substitutions saves exactly one step.
    above = _case(
        "above-maximum",
        (_row(11, price + step, 90000, accounts), _row(29, price - step, 280000, accounts)),
        (_row(29, price, 105000, 4097), _row(11, price - 2 * step, 320000, 4097)),
        (standard,),
        2 * block,
    )

    # Discount and premium cancel for every account and load. Only one
    # outside account can use the one-unit discount on the smallest load.
    extra = _row(53, price, 175000, 1)
    small_discount = _row(11, price - 1, 98000, 2)
    residual = _case(
        "one-microdollar",
        (home, extra, home),
        (discount, small_discount, premium),
        (heavy, single),
        1,
    )

    # The standard load gives two blocks. The two bids from supplier 29
    # cancel on the single item. Only its one account pays one extra unit.
    ceiling = _case(
        "signed-maximum",
        (home, _row(29, price, 245000, 1), home),
        (discount, _row(11, price + 1, 360000, 2), _row(29, price + step, 285000, 2)),
        (single, standard),
        2 * block - 1,
    )

    # Every eligible pair loses three steps. One cohort qualifies for
    # two half loads, two other cohorts for two halves plus one full load.
    cheaper = _row(29, price - step, 290000, accounts)
    loss = _case(
        "tiered-loss",
        (cheaper, _row(11, price + step, 130000, accounts), cheaper),
        (_row(11, price + 2 * step, 325000, 4097), _row(29, price + 4 * step, 98000, 4096)),
        (half, standard, half),
        -15 * block,
    )

    # At level i there are 3+i cohorts. Bid j gives a margin of i+j
    # steps. Summing over j other than i gives 3*i, hence 30 blocks.
    levels = ((2, 41), (-1, 7), (0, 5), (-2, 19), (1, 3))
    tariffs = tuple(
        _row(code, price + i * step, (3 - i) * step, accounts)
        for i, code in levels
        for _ in range(3 + i)
    )
    offers = tuple(
        _row(code, price - i * step, (3 + i) * step, 4097)
        for i, code in reversed(levels)
    )
    ladder = _case("reversed-prices", tariffs, offers, (standard,), 30 * block)
    return empty, excluded, floor, above, residual, ceiling, loss, ladder
