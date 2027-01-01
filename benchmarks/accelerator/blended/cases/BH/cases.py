"""Exact totals for repeated roots, nearly coincident lines and constant tests."""


def cases():
    m = 10**15
    k = m - 1

    # Only the final sample makes (x-k)^2 nonpositive.
    last = ("if", "x", "<=", 1, -2*k, k*k, ("*", "x", ("*", "y", "y")), -11)
    last_cost = k * ((5*k + 2) // 7)**2 - 11*k

    # Here y = -1 - x//8. The negative square is strictly negative
    # except at the five remaining positions of the final eight-wide step.
    n = m - 3
    level = m // 8
    plateau = ("if", "y", "<", -1, -2*level, -level**2,
               ("*", 3, "x"), ("*", "x", "y"))
    # The five exceptional indices have mean m-6.
    plateau_cost = 3 * (n*(n-1)//2) - (level+3) * 5 * (m-6)

    # With -y = m*(x+1), the two strict linear tests disagree exactly
    # at x=m-2. At the last index both very large products cancel.
    threshold = m * (m-1)
    product = ("*", "x", "y")
    adjacent = ("-", ("if", "y", ">", 0, -1, 1-threshold, product, 3),
                     ("if", "y", ">", 0, -1, -threshold, product, 3))
    adjacent_cost = -(m-2)*threshold - 3

    # Four constant predicates select x*y^2. At x=2j and 2j+1 the
    # contribution is (4j+1)*j^2. Sum cubes and squares separately.
    h = 10**14
    tri = h*(h-1)//2
    constants = ("*",
                 ("if", "x", "!=", 0, 0, 0, -13,
                  ("if", "y", ">", 0, 0, m*m, "x", 4)),
                 ("if", "y", "==", 0, 0, 0,
                  ("if", "x", "<", 0, 0, -m*m, ("*", "y", "y"), 52), 7))
    constant_cost = 4 * tri**2 + tri*(2*h-1)//3

    # A flat floor gives y=-2 throughout, so the scaled square is zero.
    # The linear root is r+1/m. The first r+1 indices pay x^2, then -2x.
    length = 9 * 10**14 + 7
    r = m // 2
    scale = 10**29
    fraction = ("if", "y", ">=", -scale, -4*scale, -4*scale,
                ("if", "x", "<", 0, m, -m*r-1, ("*", "x", "x"), product), 101)
    fraction_cost = r*(r+1)*(2*r+1)//6 - (length*(length-1) - r*(r+1))

    # The half-integral root 9/2 never occurs. Decreasing y hits -12
    # at x=5, then skips -13. All thirty other positions contribute one.
    skipped = ("if", "x", "==", 4, -36, 81, -99,
               ("if", "y", "<=", 1, 24, 144, ("*", "y", ("*", "y", "y")),
                ("if", "y", "==", 1, 26, 169, 777, 1)))
    return (
        ("Final double root", m, 5, 2, 7, last, last_cost),
        ("Truncated descending plateau", n, -1, -1, 8, plateau, plateau_cost),
        ("Adjacent intercepts", m, -m, -m, 1, adjacent, adjacent_cost),
        ("Zero and constant predicates", 2*h, 1, 0, 2, constants, constant_cost),
        ("Fractional linear cutoff", length, 0, -7, 4, fraction, fraction_cost),
        ("Skipped and fractional roots", 31, -5, 1, 2, skipped, 30 - 12**3),
    )
