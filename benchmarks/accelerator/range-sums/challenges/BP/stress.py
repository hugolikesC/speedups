"""Symmetric sums, signed residues and empty affine ranges."""

from math import comb


def _power(base, exponent):
    """Form a product tree, counting repeated occurrences separately."""
    result = base
    for _ in range(1, exponent):
        result = ("*", result, base)
    return result


def cases():
    x, y, z, w, t = (("var", i) for i in range(5))
    examples = []

    # Exchange (x, z) with (y, w). Only the determinant changes sign.
    n = 10**15
    bounds = ((n,), (n, 0), (0, 1, 0), (0, 0, 1, 0), (0, 0, 0, 1, 1))
    det = ("-", ("*", x, w), ("*", y, z))
    scale = ("*", ("+", ("+", x, y), 1),
             ("+", _power(("+", t, 1), 2), ("*", z, w)))
    examples.append(("swapped branches", bounds, ("*", det, scale), 0))

    # The square cancels. In the last column, y-x runs from n down to 1.
    # For positive r the product at -r is -7! times C(r+3, 7).
    n = 10**15 - 1
    gap = ("-", x, y)
    product = gap
    for root in (1, 2, 3):
        product = ("*", product, ("-", _power(gap, 2), root * root))
    examples.append(("extra column", ((n,), (n + 1, 0)), product,
                     -5040 * comb(n + 4, 8)))

    # Opposite z positions cancel the fifth powers. Writing y = x + h,
    # the remainder per row is -1000000 * (2*x+h)*h. The linear part
    # vanishes for -x <= h <= x. Summing squares gives the fourth degree term.
    n = 10**14 + 37
    bounds = ((n,), (1, 2), (0, 1, 1))
    centre = ("-", ("+", ("*", 2, z), 1), ("+", x, y))
    weight = ("*", ("+", x, 1), ("+", y, 1))
    expr = ("+", ("*", _power(centre, 5), weight),
            ("*", 1000000, ("-", x, y)))
    expected = -1000000 * (n - 1) * n * n * (n + 1) // 6
    examples.append(("reflected rows", bounds, expr, expected))

    # For each x, the remaining four indices choose four decreasing values
    # from n+x. The weights are 12 times the fourth difference stencil.
    n = 10**15 - 57
    bounds = ((5,), (n, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    u = _power(("-", x, 2), 2)
    stencil = ("+", 72, ("*", u, ("-", ("*", 35, u), 155)))
    examples.append(("fourth difference", bounds, stencil, 12))

    # Summing over y subtracts adjacent widths. The 8*x shift disappears.
    # The two remaining signed heights give n - (n + 1).
    n = 10**15
    bounds = ((2,), (2, 0), (n, 1, 0), (n, 8, 1, 0))
    # A - (-A - s) translates s by 2*A. Undo five such translations
    # in the other direction to exercise depth 24 and right subtraction.
    sign = ("-", ("*", 2, y), 1)
    for step in (1000000,) * 5 + (-1000000,) * 5:
        sign = ("-", step, ("-", -step, sign))
    signs = ("*", ("-", 1, ("*", 2, x)), sign)
    examples.append(("single lost unit", bounds, signs, -1))

    # All interior endpoints occur once with each sign.
    n = 10**12 + 123456789
    diff = ("-", _power(x, 9), _power(("+", x, 1), 9))
    examples.append(("ninth powers", ((n,),), ("*", -1000000, diff),
                     1000000 * n**9))

    # Swapping y,z removes the cubic term. Reflecting both within their
    # square makes the average width y+z equal to m-1 for the even term.
    bounds = ((5,), (1, 2), (1, 2, 0), (0, 0, 1, 1))
    delta = ("-", y, z)
    odd = ("*", _power(delta, 3), _power(("+", ("*", 2, w), 1), 3))
    expr = ("+", _power(delta, 2), odd)
    expected = sum((m - 1) * m**2 * (m**2 - 1) // 6 for m in (1, 3, 5, 7, 9))
    examples.append(("uneven widths", bounds, expr, expected))

    # Four strictly decreasing nonnegative indices cannot start below three.
    bounds = ((3,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (1, 8, 8, 8, 8))
    examples.append(("unreachable tail", bounds, -1000000, 0))

    return tuple(examples)
