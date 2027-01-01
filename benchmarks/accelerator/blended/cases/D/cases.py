"""Integer roots one unit inside or outside the first and last sampled levels."""


def cases():
    limit = 10**15
    square_y = ("*", "y", "y")
    cube_x = ("*", "x", ("*", "x", "x"))

    # The roots n-2 and n surround the very last index. The strict test
    # counts only that position, where the rounded line is already large.
    n = limit
    last_y = ((limit - 1) * (n - 1) - limit) // 7
    last = ("Last index between two roots", n, limit - 1, -limit, 7,
            ("if", "x", "<", 1, 2 - 2*n, n*(n - 2),
             ("*", ("+", "x", 1), square_y), -2),
            n * last_y**2 - 2*(n - 1))

    # Roots -1 and 1 leave two indices. Their rounded values are -1 and
    # -2, so the double root of the inner test selects only the second.
    n = limit - 3
    early = ("if", "y", "==", 1, 4, 4, -7, ("*", "y", square_y))
    first = ("Inclusive upper root at the second index", n, -5, -1, 3,
             ("if", "x", ">=", -1, 0, 1, early, 5), 5*(n - 2) - 8)

    # Each negative y occurs three times. Roots -h-1 and -h+1 leave only
    # the last plateau. Removing its middle index keeps weights n-2 and n.
    h = 10**14 + 1
    n = 3*h
    keep = ("if", "x", "!=", 0, 1, 2 - n,
            ("*", ("+", "x", 1), square_y), 0)
    plateau = ("Last descending plateau with a missing middle", n, -1, -1, 3,
               ("if", "y", ">", -1, -2*h, 1 - h*h, keep, 0), (2*n - 2)*h*h)

    # The initial y is low. Its lower neighbor never occurs, but low+1
    # occurs at indices 1 through 4. Replace their four cubes by x*y.
    low = -(limit // 4)
    n = 10**12 + 27
    neighbors = ("Only the upper neighbor of the first level occurs",
                 n, 1, 4*low + 3, 4,
                 ("if", "y", "!=", 1, -2*low, low*low - 1, cube_x, ("*", "x", "y")),
                 (n*(n-1)//2)**2 - 100 + 10*(low+1))

    # One below the last y lies in a gap. Put i=x+1, so x*y*y equals
    # limit squared times (i cubed minus i squared). Sum to n-1, then
    # subtract the final y in place of charging the last ordinary term.
    n = limit
    tri = (n-1)*n//2
    skipped = ("Root one below the final large jump", n, limit, limit, 1,
               ("if", "y", "<=", 0, 1, 1 - limit**2,
                ("*", "x", square_y), ("-", 0, "y")),
               limit**2 * (tri**2 - tri*(2*n-1)//3 - 1))

    # The two interior neighbors of the endpoints are 1 and 35. Their
    # y values are -1 and -60 respectively, giving cubes of 2 and 95.
    delta = ("-", "x", "y")
    inside = ("Both roots one index inside the ends", 37, -7, 5, 4,
              ("if", "x", "==", 1, -36, 35, ("*", delta, ("*", delta, delta)), 0),
              2**3 + 95**3)
    return last, first, plateau, neighbors, skipped, inside
