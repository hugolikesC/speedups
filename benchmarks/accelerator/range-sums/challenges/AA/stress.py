"""Exact totals for constant charges on eight nested loop domains."""


def _product(value, count):
    tree = value
    for _ in range(count - 1):
        tree = ("*", tree, value)
    return tree


def cases():
    upper = 10**15
    x, y, z, w = (("var", i) for i in range(4))

    # (x-y)(x+y) - (x*x-y*y) vanishes before multiplication by z**5.
    difference = ("-", ("*", ("-", x, y), ("+", x, y)),
                  ("-", ("*", x, x), ("*", y, y)))
    cancelled = ("+", 19, ("*", difference, _product(z, 5)))
    # For m = 3*x+2 choices of y, the z counts sum to m*(x+m).
    # Summing 12*x**2 + 14*x + 4 from zero through a-1 gives 4*a**3+a**2-a.
    a = 10**12 + 17

    # Only y=1 reaches the body, with z=0. The w loop then has x+3 terms.
    thin = ("-", ("*", -11, y), ("*", z, w))
    b = 10**14 + 3

    # Each five-element subset occurs once, in strictly decreasing order.
    c = 10**13 + 31
    decreasing = c * (c - 1) * (c - 2) * (c - 3) * (c - 4) // 120

    # A 32-literal constant with 31 multiplications and 24 levels.
    folded = ("*", _product(-1000000, 23), _product(999983, 9))
    charge = (-1000000)**23 * 999983**9
    h = upper - 1

    return (
        ("negative-line", ((h,),), -1000000, -1000000 * h),
        # The first inner range is empty, and later lengths grow by eight.
        ("eight-step", ((upper,), (0, 8)), 1000000,
         4000000 * upper * (upper - 1)),
        ("degree-seven", ((a,), (2, 3), (1, 1, 2)), cancelled,
         19 * a * (4 * a**2 + a - 1)),
        ("thin-domain", ((b,), (2, 0), (0, 0, 1), (2, 1, 1, 1)), thin,
         -11 * (b * (b + 5) // 2)),
        ("descending-five",
         ((c,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1)),
         -23, -23 * decreasing),
        ("deep-constant-box",
         ((h,), (h, 0), (h, 0, 0), (upper, 0, 0, 0), (2, 0, 0, 0, 0)),
         folded, charge * 2 * h**3 * (h + 1)),
        # The first position can only be zero, so 8*x is always zero.
        ("empty-middle", ((1,), (upper, 8), (0, 8, 0), (upper, 0, 0, 4)),
         37, 0),
        ("zero-on-live-domain",
         ((3,), (1, 1), (0, 1, 1), (1, 1, 0, 1), (0, 1, 2, 1, 1)),
         0, 0),
    )
