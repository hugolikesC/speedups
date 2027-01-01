"""Exact controls for signed offsets and long stretches of equal rounded values."""


def _linear(stop):
    """Sum integers starting at zero and ending just before stop."""
    return stop * (stop - 1) // 2


def _squares(stop):
    return stop * (stop - 1) * (2 * stop - 1) // 6


def cases():
    limit = 10**15
    xx = ("*", "x", "x")
    yy = ("*", "y", "y")
    cube = ("*", yy, "y")

    # The first limit-1 positions have y=-1. Only the final position has
    # y=0, so it contributes its cube instead of a negative square.
    last = limit - 1
    switch = ("if", "y", "<", 0, limit**2, 0, ("*", "y", xx), ("*", "x", xx))
    final_tick = ("final-tick", limit, 1, -last, limit, switch,
                  last**3 - _squares(last))

    # The descending line stays at zero through the midpoint itself.
    # Only that position earns eleven times x. Later positions earn -x.
    mid = limit // 2
    bonus = ("if", "x", ">=", 0, 1, -mid, ("*", 11, "x"), "x")
    change = ("if", "y", "==", 1, 0, 0, bonus, ("*", "y", "x"))
    midpoint = ("midpoint", limit, -1, mid, limit, change,
                2 * _linear(mid + 1) - _linear(limit) + 10 * mid)

    # The five levels -2 through 2 occupy 1, k, k, k+1, k positions.
    # The adjacent roots 0 and 1 select the middle two weighted ranges.
    k = 10**14 + 7
    d = 3 * k + 1
    weighted = ("*", "x", ("+", 2, "y"))
    adjacent = ("if", "y", "<=", 1, -1, 0, weighted, cube)
    zero_sum = _linear(2*k + 1) - _linear(k + 1)
    one_sum = _linear(3*k + 2) - _linear(2*k + 1)
    uneven = ("uneven-thirds", 4*k + 2, 3, -d - 1, d, adjacent,
              -8 - k + 2*zero_sum + 3*one_sum + 8*k)

    # Level 2 lasts one tick, then each of 1, 0, -1, -2, -3 lasts h.
    # The two roots of 1-y*y give opposite signs to two sums of squares.
    h = 10**14
    roots = ("if", "y", "!=", -1, 0, 1, ("*", 5, "y"), ("*", "y", xx))
    falling = ("separate-roots", 5*h + 1, -2, 4*h + 1, 2*h, roots,
               10 - 25*h + _squares(h + 1) - _squares(3*h + 1) + _squares(2*h + 1))

    # On block j, y=-(m+j). There are m full blocks of negative cubes,
    # m full blocks of squares and a single final square. The sum of
    # consecutive cubes from zero equals the square of their sum.
    m = 10**7
    width = 40_000_003
    powers = ("if", "y", ">", 0, 1, 2*m, cube, yy)
    negatives = _linear(m)**2 - _linear(2*m)**2
    positives = _squares(3*m) - _squares(2*m)
    many = ("many-plateaus", 2*m*width + 1, -1, -(m-1)*width - 1, width,
            powers, width*(negatives + positives) + (3*m)**2)

    # At x=95 the rounded value becomes 3. The two positive runs
    # contribute 3 times 1..47 and 4 times 48..92 after subtracting 94.
    charge = ("if", "y", ">=", 0, 1, -3,
              ("*", "y", ("-", "x", 94)), ("-", 0, "y"))
    short = ("short-shift", 187, 1, 46, 47, charge,
             -47*3 + 3*_linear(48) + 4*(_linear(93) - _linear(48)))
    return final_tick, midpoint, uneven, falling, many, short
