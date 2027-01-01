"""Exact controls for decreasing rounded readings near either endpoint."""


def cases():
    limit = 10**15
    x2 = ("*", "x", "x")
    y2 = ("*", "y", "y")

    # The first and last readings are 1 and -1. Every interior day
    # contributes x cubed. The two signed endpoint fees sum to -(n-1)^2.
    plateau = ("if", "y", "==", limit**2, 0, 0,
               ("*", x2, "x"), ("*", "y", ("+", x2, 3)))
    triangle = (limit - 2) * (limit - 1) // 2
    interior = ("Zero from the second to the penultimate day",
                limit, -1, limit - 2, limit - 2, plateau,
                triangle**2 - (limit - 1)**2)

    # The line is 1-x+x/limit before flooring. The first two fees
    # are -3 and 7. For k=x-1 positive the fee is -k^3-k^2.
    negative = ("if", "y", "<", 0, limit**2, 0,
                ("-", 0, ("*", "x", y2)),
                ("if", "x", "==", 0, 1, -1, 7, -3))
    k = limit - 2
    squares = k * (k + 1) * (2 * k + 1) // 6
    early = ("One zero before a negative run",
             limit, 1 - limit, limit, limit, negative, 4 - triangle**2 - squares)

    # A steep drop skips zero and reaches floor(-1/3) at x=1.
    # Only this position belongs to the closed interval [-1,0].
    n = 10**12 + 17
    narrow = ("if", "y", "<=", 1, 1, 0, ("-", ("*", 93, "x"), "y"),
              ("if", "y", ">", 0, 1, 0, y2, ("*", 2, "x")))
    jump = ("Skipped zero beside minus one", n, -limit, limit - 1, 3,
            narrow, ((limit - 1) // 3)**2 + 94 + n * (n - 1) - 2)

    # There is one reading m, then five of each value m-1 down to
    # zero. The last two are -1, distinguished by a repeated x root.
    m = limit // 5 - 1
    n = 5 * m + 3
    z = ("+", "y", 1)
    last = ("if", "x", "==", 1, -2 * (n - 2), (n - 2)**2, 31, -37)
    fifths = ("if", "y", ">=", 0, 1, 0, ("*", ("*", z, z), z), last)
    grouped = ("Five zeros before the final pair", n, -1, 5 * m, 5, fifths,
               (m + 1)**3 + 5 * (m * (m + 1) // 2)**2 + 31 - 37)

    # Every three rows, 7*x+3*y takes each of b, b-1 and b-2 once.
    # The two quadratic roots y=0 and y=-2 occur at the last two
    # positions. Replace their squares of 7*x+3*y by squares of x.
    blocks = 10**13 + 1
    n = 3 * blocks
    p = n - 2
    b = 7 * p + 1
    level = ("+", ("*", 7, "x"), ("*", 3, "y"))
    roots = ("if", "y", ">", 1, 2, 0, ("*", level, level), x2)
    baseline = blocks * (b**2 + (b - 1)**2 + (b - 2)**2)
    adjacent = ("Two roots on adjacent final rows", n, -7, b, 3, roots,
                baseline - (7 * p)**2 - b**2 + p**2 + (p + 1)**2)

    # Readings by inspection are 2, 1, 0, -2, -3, -4, -5, -7.
    charge = ("if", "y", "!=", 0, 1, 0, ("*", "y", ("+", "x", 1)),
              ("if", "x", "==", 1, -4, 4, 10000, -10000))
    small = ("Zero followed by a missing level", 8, -5, 10, 4, charge,
             2 + 2 + 10000 - 8 - 15 - 24 - 35 - 56)
    return interior, early, jump, grouped, adjacent, small
