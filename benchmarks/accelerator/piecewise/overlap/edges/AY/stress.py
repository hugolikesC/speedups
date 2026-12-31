"""Large schedules with two conditional charges per position."""


def cases():
    # The positive roots square to m*m + 1 and m*m - 1. Neither is integral.
    # Below m both rates apply. At m only the first applies. One slot follows.
    n = 10**15
    m = n - 2
    close = ("*", ("if", "<", 1, 0, -m*m - 1, 7, -2),
                  ("if", "<=", 1, 0, 1 - m*m, -3, 5))
    close_total = -21*m + 35 - 10

    # (x-p)*(2*q+1-2*x) vanishes at p and q plus one half.
    # The strict rate covers p+1 through q. The inclusive rate also covers p.
    size = 10**12
    p, q = 100_000_000_003, 700_000_000_013
    b, c = 2*p + 2*q + 1, -p*(2*q + 1)
    lip = ("*", ("if", ">", -2, b, c, -4, 3),
                ("if", ">=", -2, b, c, 2, 11))
    lip_total = -8*(q - p) + 6 + 33*(size - (q - p) - 1)

    # All four roots lie halfway between slots. The bands cover 1..3k
    # and 2k..4k-1. Both and neither each cover k+1 slots.
    k = 200_000_000
    bands = ("*", ("if", "<", 4, -12*k - 4, 6*k + 1, -5, 7),
                  ("if", "<=", 4, 4 - 24*k, (4*k - 1)*(8*k - 1), 3, -2))
    bands_total = -15*(k + 1) + 10*(2*k - 1) + 21*(k - 1) - 14*(k + 1)

    return (
        ("close", n, close, close_total),
        ("lip", size, lip, lip_total),
        ("bands", 5*k, bands, bands_total),
    )
