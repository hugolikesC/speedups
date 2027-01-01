"""Signed cubic totals, cancellation and transitions to sparse pricing."""


def cases():
    limit = 10**15
    rate = 10**6
    unit = 1 << 20
    offset, divisor = 1 << 39, 1 << 40
    cubed = (0,) * 9 + (rate,)
    credit = (0,) * 9 + (-rate,)
    four = (0,) * 9 + (4,)
    # These two polynomials charge 333333 times (y-x)^3 or (y+x)^3.
    minus = (0,) * 6 + (-333333, 999999, -999999, 333333)
    plus = (0,) * 6 + (333333, 999999, 999999, 333333)
    # The forward difference in y has only a squared term.
    squares = (0, 0, 333333, 0, 0, -999999, 0, 0, 0, 666666)
    linear = (0, 0, rate, 0, 0, 0, 0, 0, 0, 0)
    independent = (0, 0, 0, 0, 0, 0, -rate, 0, 0, 0)
    return (
        # The eight-row cutoff includes both signs at magnitude 4096.
        (0, -limit, -limit, 1, credit),
        (8, 0, -limit, limit // 4096, cubed),
        (8, 0, -limit, limit // 4096 - 1, cubed),
        (8, limit, limit, limit // 512, credit),
        (9, 0, -limit, limit // 4096, cubed),
        # Four times the cube crosses the narrow register bound exactly.
        (1, 0, unit - 1, 1, four),
        (1, 0, unit, 1, four),
        # Extreme signed heights and a long antisymmetric series.
        (limit, -limit, -limit, 1, cubed),
        (limit, limit, -limit, 1, credit),
        (limit, 2, 1-limit, 1, cubed),
        # Everything cancels except the last index on either side.
        (limit, limit-1, limit-2, limit, minus),
        (limit, 1-limit, 1, limit, plus),
        # Exact half and just above it, followed by many changes of axis.
        (limit, limit//2, 1-limit, limit, credit),
        (limit, limit//2 + 1, 1-limit, limit, credit),
        (limit, 498454011879264, limit, 806515533049393, squares),
        (limit, -498454011879264, -limit, 806515533049393, squares),
        # A maximal negative scalar sum before multiplying by the price.
        (unit, -unit, -offset, 1, linear),
        # Meet all four counting limits, then exceed one at a time.
        (unit, unit, -offset, divisor, linear),
        (unit+1, unit, -offset, divisor, linear),
        (unit, unit+1, -offset, divisor, linear),
        (unit, unit, -offset-1, divisor, linear),
        (unit, unit, -offset, divisor+1, linear),
        # The same sparse test with cubic differences and with no y cost.
        (unit, unit, -offset, divisor, squares),
        (limit, -limit, limit, limit-1, independent),
    )
