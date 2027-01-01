"""Small witnesses for the changes of slope, branch and polynomial form."""


def probes():
    m = 10**15

    # Nonintegral slope, yet y = -x-1 throughout. The cubic folds to
    # (2*x+1)*(x+1), with total m*(m+1)*(4*m-1)//6.
    affine = ("*", ("-", "x", "y"), ("*", ("+", "x", "y"), "y"))

    # The decreasing levels begin 7, 5, 3, 0. Adjacent roots at 2 and 3
    # give coincident switches, but only the root at 3 is actually visited.
    skipped = ("if", "y", "==", 1, -5, 6, ("+", "x", 8), -3)

    # y stays at -1. Its negative square touches zero everywhere.
    # The inner square selects just x=18 and exercises scalar subtraction.
    touch = ("if", "x", "<=", 1, -36, 324, ("-", 3, ("*", "x", "x")), 7)
    flat = ("if", "y", ">=", -1, -2, -1, touch, ("*", "x", "y"))

    # After removing the signed whole parts the residual heights are
    # 0, 1, 1, 1. This reaches the single-strip exit of the floor sum.
    strip = (4, -13, -19, 8, "y")

    # Both factors switch at x=9. The first has another switch at 3.
    # Their product changes degree and includes signed cubic terms.
    first = ("if", "x", "<", 1, -11, 18, ("-", "x", "y"), 3)
    second = ("if", "y", ">", 0, -2, 9,
              ("*", ("+", "x", "y"), ("-", 3, "y")), ("-", "y", 5))

    # A single exceptional last row survives subtraction of huge prefixes.
    r = m - 1
    cubic = ("*", ("-", "y", "x"), ("*", "y", "y"))
    final = ("if", "x", "!=", 1, -2*r, r*r, 0, cubic)
    return (
        (m, 1-m, -m, m, affine),
        (12, -7, 23, 3, skipped),
        (37, -1, -1, 37, flat),
        strip,
        (23, 2, -2, 3, ("*", first, second)),
        (m, -11, 1, 7, final),
    )
