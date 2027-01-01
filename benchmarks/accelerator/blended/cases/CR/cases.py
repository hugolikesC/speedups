"""Fee schedules for pairs of consecutive items, starting at position zero."""


def _squares(count):
    """Sum of j squared for 0 <= j < count."""
    return count * (count - 1) * (2 * count - 1) // 6


def cases():
    """Derive totals by counting whole pairs and any unpaired items."""
    m = 10**15
    k = m // 2
    # For y = floor(x/2), this is the indicator of a second item.
    odd = ("-", "x", ("*", 2, "y"))

    # Both roots belong to the final pair. Each pair pays three units.
    final_fee = ("if", "x", "<=", 1, -(2*m - 3), (m-2)*(m-1), 89, 11)
    final = (
        "last-pair-premium", m, 1, 0, 2,
        ("*", ("+", 1, odd), final_fee),
        3 * (11 * (k - 1) + 89),
    )

    # The x rate expires one item before the y rate begins. Only the
    # second item at 2*r+1 incurs the temporary handling fee of 79.
    r = m // 3
    n = m - 1
    handling = ("if", "x", "<", 0, 1, -(2*r + 1), 9,
                ("if", "y", "<", 0, 1, -(r + 1), 79, 15))
    temporary = (
        "one-item-handling", n, 1, 0, 2,
        ("+", 20, ("*", odd, handling)),
        20*n + 9*r + 79 + 15*(n//2 - r - 1),
    )

    # Each completed pair j contributes its rate times j squared.
    # The closed discount interval saves five per unit at both roots too.
    h = 10**13 + 1
    lo, hi = h // 3, h - 2
    rate = ("if", "y", ">=", -1, lo + hi, -lo*hi, 2, 7)
    volume = (
        "paired-volume-discount", 2*h + 1, 1, 0, 2,
        ("*", rate, ("*", odd, ("*", "y", "y"))),
        7*_squares(h) - 5*(_squares(hi + 1) - _squares(lo)),
    )

    # (1-x)//2 = -(x//2). Each pair pays for two then three units.
    # The roots select a complete pair and the final unpaired item.
    n = m - 3
    p, q = 7, n // 2
    second = ("-", "x", ("*", 2, ("-", 0, "y")))
    special = ("if", "y", "==", 1, p + q, p*q, 9, 33)
    reverse = (
        "descending-pair-credit", n, -1, 1, 2,
        ("*", ("+", 2, second), special),
        33*(5*q + 2) - 24*(5 + 2),
    )

    # With y = ceil(x/2), x-2*y and its cube are -1 at odd positions
    # and zero elsewhere. Only the final odd position reaches y = k.
    refund = ("if", "y", "!=", 1, -2*k, k*k, 7, 17)
    cube = ("*", odd, ("*", odd, odd))
    rebates = (
        "last-item-refund", m, k, k, m,
        ("+", 19, ("*", cube, refund)),
        19*m - 7*k - 10,
    )

    # Five even positions lie strictly between 3 and 13, four outside.
    # Of eight odd positions only x=7 receives the waiver.
    first_price = ("if", "x", ">", -1, 16, -39, 12, 4)
    second_price = ("if", "y", "==", 0, 1, -3, 0, 5)
    waiver = (
        "two-rates-and-waiver", 17, 1, 0, 2,
        ("+", ("*", ("-", 1, odd), first_price), ("*", odd, second_price)),
        5*12 + 4*4 + 7*5,
    )
    return final, temporary, volume, reverse, rebates, waiver
