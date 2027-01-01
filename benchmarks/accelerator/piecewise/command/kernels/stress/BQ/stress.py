"""Integer totals whose highest binomial weights matter."""


def cases():
    # Ordered selections of eight earlier items have only one nonzero
    # initial forward difference. Five independent million-way choices
    # make its product with C(64,9) exceed 128 bits.
    ordered = "x"
    for k in range(1, 8):
        ordered = ("*", ordered, ("-", "x", k))
    trillion = ("*", 1_000_000, 1_000_000)
    options = ("*", 1_000_000, ("*", trillion, trillion))
    selections = ("*", options, ordered)

    # Reverse a charge for eight independent choices with replacement.
    # C(65536,9) fits signed 128 bits. Before division by nine it does not.
    rank = ("+", "x", 1)
    square = ("*", rank, rank)
    fourth = ("*", square, square)
    reversal = ("-", 0, ("*", fourth, fourth))

    # A production line switches from four to eight independent stages.
    # C(15000,5) fits signed 64 bits but five times that value does not.
    # The following stretch also needs a ninth weight beyond 128 bits.
    stages = ("if", "<", 0, 1, -15_000, fourth, ("*", fourth, fourth))

    # Settle matching deviations on opposite sides of a reference level.
    # Moving the tariff boundary one place early leaves a small imbalance
    # after cancellation of two large eighth-power sums.
    center = ("*", 100, trillion)
    offset = ("-", "x", center)
    square = ("*", offset, offset)
    fourth = ("*", square, square)
    sign = ("if", "<", 0, 1, 1 - 10**14, 1, -1)
    balance = ("*", sign, ("*", fourth, fourth))

    return (("selections", 64, selections),
            ("reversal", 65_536, reversal),
            ("stages", 10**12 + 39, stages),
            ("balance", 2 * 10**14 + 1, balance))
