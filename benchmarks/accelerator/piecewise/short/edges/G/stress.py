"""Two-slot scheduling costs at exact and fractional points of contact."""


def cases():
    half = 5 * 10**29
    # Only slot one reaches the maximum of -half*(x-1)**2.
    # The charges are 12 and -17.
    refund = ("if", ">=", -half, 10**30, -half, ("-", "x", 18), 12)

    # The strict test excludes the repeated root at zero.
    # The paired charges are 2*7 = 14 and (-5)*(-11) = 55.
    paired = ("*", ("if", "<", -7, 0, 0, -5, 2),
              ("if", "!=", 0, 3, -3, 7, -11))

    # The repeated root of -(2*x-1)**2 lies between slots.
    # The two costs are 10**24 and 10**24 - 1.
    units = ("*", 1_000_000, 1_000_000)
    capacity = ("-", ("*", ("if", "==", -4, 4, -1, 99, units), units), "x")
    return (
        ("refund", refund, -5),
        ("paired", paired, 69),
        ("capacity", capacity, 1_999_999_999_999_999_999_999_999),
    )
