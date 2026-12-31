"""Exact costs for upward and downward quadratic gates on integer indices."""


def cases():
    n = 10**15
    cap = 10**30
    square = ("*", "x", "x")
    fourth = ("*", square, square)

    # At zero the strict gate fails and the inclusive gate succeeds.
    singleton = (
        "singleton", 1,
        ("+", ("if", "<", cap, -cap, 0, 31, 29),
              ("if", ">=", -cap, cap, 0, -7, 13)),
        22,
    )

    # The two endpoints are accepted by both tests. Only the middle
    # integer lies strictly between them.
    r = n - 4
    s = r + 2
    convex = (
        "convex", n,
        ("if", "<=", 1, -r-s, r*s, square, -3),
        r*r + (r+1)**2 + s*s - 3*(n-3),
    )
    concave = (
        "concave", n,
        ("if", "<=", -1, r+s, -r*s, square, -3),
        n*(n-1)*(2*n-1)//6 - (r+1)**2 - 3,
    )

    # One integer lies between the half-integer roots of 1 - 4*(x-k)^2.
    # The upward parabola on the other branch never reaches zero.
    k = n//4
    halfstep = (
        "halfstep", n-5,
        ("if", ">=", -4, 8*k, 1-4*k*k, ("-", "x", 8),
         ("if", "<", 1, -2*k, k*k+1, 1000000, 2)),
        k-8 + 2*(n-6),
    )

    # Both strict tests hold exactly when x^2 differs from k^2 by less
    # than one. Their values at k are both one.
    k = n-2
    pinpoint = (
        "pinpoint", n,
        ("*", ("if", ">", 1, 0, 1-k*k, fourth, 0),
              ("if", ">", -1, 0, 1+k*k, fourth, 0)),
        k**8,
    )

    # Consecutive root pairs share exactly one point. Only r and s
    # contribute, with different multipliers on those two positions.
    r, s, t = n-4, n-3, n-2
    adjacent = (
        "adjacent", n,
        ("*", ("if", "==", 1, -r-s, r*s, ("-", 1, "x"), 0),
              ("if", "!=", -1, s+t, -s*t, 9, -11)),
        9*(1-r) - 11*(1-s),
    )

    # Opposite multiples of (x-3)^2 have a common double root.
    scale = 10**29
    tangent = (
        "tangent", 17,
        ("-", ("if", ">=", -scale, 6*scale, -9*scale, 1000000, -1),
              ("if", ">", scale, -6*scale, 9*scale, "x", -1000000)),
        2000000 - 16 - (16*17//2 - 3),
    )

    # Cancelling the same large quartic on each side of a product leaves
    # 7*x precisely on the intersection of (a,b) and [c,d].
    a, b, c, d = n//5, 3*n//5, 2*n//5, 4*n//5
    charge = ("*", ("*", 1000000, 1000000), fourth)
    bill = ("if", "<", 1, -a-b, a*b, ("+", charge, "x"), charge)
    rebate = ("if", ">=", -1, c+d, -c*d, ("-", 7, charge), ("-", 0, charge))
    overlap = (
        "overlap", n-3,
        ("*", ("-", bill, charge), ("+", rebate, charge)),
        7*(b-c)*(b+c-1)//2,
    )
    return singleton, convex, concave, halfstep, pinpoint, adjacent, tangent, overlap
