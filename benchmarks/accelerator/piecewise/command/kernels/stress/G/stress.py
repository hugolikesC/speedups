"""Equal charges and credits whose running balances exceed 64 bits."""


def cases():
    million = 1000000
    # Thirty-two equal charges then thirty-two refunds. Each line fits int64.
    batch = ("*", million, million)
    rate = ("if", "<", 0, 1, -32, million, -million)
    refunds = ("*", batch, rate)

    # Mirrored loads receive opposite rates. The unpaired peak is exempt.
    mid = 65535
    load = ("*", "x", ("-", 2 * mid, "x"))
    squared = ("*", load, load)
    side = ("if", ">", 0, 1, -mid, 13, -13)
    tariff = ("if", "==", 1, -2 * mid, mid * mid, 0, side)
    peak = ("*", tariff, ("*", squared, squared))

    # The middle half and the outer quarters have equal counts and means.
    # Billing the increasing quantities x+1 at opposite rates nets to zero.
    q = 10**15 // 4
    tier = ("if", "<=", 1, 1 - 4 * q, q * (3 * q - 1), -37, 37)
    volume = ("*", ("+", "x", 1), tier)

    # Reverse two final ledger entries in their original order. The four
    # nonzero lines are a large charge, one unit, then both credits.
    n = 10**15 - 1
    unit = ("if", "==", 1, 4 - 2 * n, (n - 3) * (n - 1), 1, 0)
    amount = ("if", "==", 1, 6 - 2 * n, (n - 4) * (n - 2),
              ("*", batch, batch), unit)
    sign = ("if", "<", 0, 1, 2 - n, 1, -1)
    reversal = ("*", amount, sign)

    return (
        ("refunds", 64, refunds),
        ("peak", 2 * mid + 1, peak),
        ("volume", 4 * q, volume),
        ("reversal", n, reversal),
    )
