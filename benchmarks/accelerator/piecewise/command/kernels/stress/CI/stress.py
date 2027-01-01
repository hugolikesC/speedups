"""Synthetic signed adjustments with large units and short rate changes."""


def _product(*terms):
    value = terms[0]
    for term in terms[1:]:
        value = ("*", value, term)
    return value


def cases():
    units = (-1000000, 1000000, 250000, 640000, 125000, 500000, 400000, 900000)
    credit = _product(*units)
    odd = _product(-999999, 999991, 955555, 777777, 999999)
    square = ("*", "x", "x")

    # The two pairs of roots pick alternating credits on the even slots.
    alternating = ("if", "==", 1, -4, 0, credit,
                   ("if", "==", 1, -8, 12, odd, square))

    # Two billing blocks trade identical credits and squared local charges.
    # Reversing the product order must preserve the single rounding adjustment.
    half = 65536
    local = ("-", "x", half)
    left = ("if", "<", 0, 1, -half, credit, ("*", local, local))
    right = ("if", ">=", 0, 1, -half, _product(*units[::-1]), square)
    balanced = ("+", ("-", left, right), ("if", "==", 0, 1, -half, 1, 0))

    # Two negative factors coincide for two slots. The next slot has one.
    m = 10**15 - 3
    crossover = ("*", ("if", "<=", 1, -2*m, m*m-1, odd, square),
                 ("if", ">", 0, 1, -m, "x", credit))

    # Four quadratic rates give degree eight away from the rebate windows.
    # The last two windows overlap, reversing the product's sign twice.
    def band(r):
        middle = 10**13 + 4*r
        return ("if", "<=", 1, -2*middle, middle*middle-r*r, credit, square)

    staggered = _product(band(0), band(1), band(2), band(3))
    return (("alternating", 8, alternating), ("balanced", 2*half, balanced),
            ("crossover", 10**15, crossover), ("staggered", 10**14, staggered))
