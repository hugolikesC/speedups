"""Exact sums for downward-opening quadratics with two distinct roots."""


def _gate(var, rel, r, s, yes, no, scale=1):
    # -scale * (t-r) * (t-s) is positive strictly between its two roots.
    return ("if", var, rel, -scale, scale*(r+s), -scale*r*s, yes, no)


def _squares(stop):
    """Sum of x squared over 0 <= x < stop."""
    return (stop-1)*stop*(2*stop-1)//6


def cases():
    """Return six fixed inputs with totals obtained from their active rows."""
    limit = 10**15

    # The discriminant is just 9 despite a product just below 10**30.
    # The floor of -x + (limit-1)/limit is -x. Only the two root rows
    # replace the default charge, including the very last row.
    r, s = limit-4, limit-1
    bonus = ("*", ("-", "x", 5), ("*", "y", "y"))
    expr = _gate("x", "==", r, s, bonus, -7)
    answer = (r-5)*r*r + (s-5)*s*s - 7*(limit-2)
    final_pair = ("final-pair", limit, -limit, limit-1, limit, expr, answer)

    # y = -1 - floor(x/h). Only two full blocks receive rebates,
    # [h,2h) at -2 and [7h,8h) at -8. Scale puts w exactly at -10**30.
    h = 10**14 - 31
    n = 9*h + 1
    rebate = _gate("y", "!=", -8, -2, 0, ("*", ("*", "x", "x"), "y"), 10**30//16)
    expr = ("+", ("-", ("*", 3, "x"), 1), rebate)
    answer = 3*n*(n-1)//2 - n
    answer -= 2*(_squares(2*h) - _squares(h))
    answer -= 8*(_squares(8*h) - _squares(7*h))
    plateaus = ("descending-plateaus", n, -1, -1, h, expr, answer)

    # The two parities of x give levels 5j and 5j+2. The first root
    # is impossible. The second occurs once, at the final odd index.
    k = 10**14 + 3
    n = 2*k + 4
    r, s = 5*k+1, 5*k+7
    reward = ("-", ("*", "y", ("*", "y", "y")), "x")
    expr = _gate("y", "==", r, s, reward, 11)
    answer = 11*(n-1) + s**3 - (n-1)
    jump = ("skipped-first-root", n, 5, 0, 2, expr, answer)

    # At x = 3j, 3j+1, 3j+2 the levels are 2j, 2j+1, 2j+1.
    # Thus the closed y window and open x window have exactly the
    # same endpoints. Their difference selects only those endpoints.
    k = (limit-10)//3
    n = 3*k+8
    closed = _gate("y", ">=", 2*k, 2*k+4, 1, 0)
    opened = _gate("x", ">", 3*k, 3*k+6, 1, 0)
    cost = ("*", ("-", "y", "x"), ("*", "x", "y"))
    expr = ("*", ("-", closed, opened), cost)
    # At a selected 3j, the cost is (-j)(3j)(2j).
    answer = -6*(k**3 + (k+2)**3)
    tied = ("coincident-windows", n, 2, 1, 3, expr, answer)

    # All intermediate y values lie strictly between the roots.
    # The two endpoint contributions differ by almost 10**90.
    n = limit - 1
    low = -limit*(n-1)
    cost = ("+", 17, ("+", "x", ("*", ("*", "y", "y"), "y")))
    expr = _gate("y", "<=", low, 0, cost, 0)
    answer = 34 + n-1 + low**3
    extremes = ("extreme-ordinates", n, -limit, 0, 1, expr, answer)

    # The inner roots occur on rows 4..5 and 41..43. The outer gate
    # admits rows 5..43 inclusively, cutting off only row 4 of those
    # two runs. Each of the 78 rows outside that window contributes -5.
    inner = _gate("y", "==", -15, 1, ("*", "x", "y"), 0)
    expr = _gate("x", "<", 5, 43, -5, inner)
    answer = -5*78 + 5 - 15*(41+42+43)
    clipped = ("clipped-pulses", 117, -3, 24, 7, expr, answer)

    return final_pair, plateaus, jump, tied, extremes, clipped
