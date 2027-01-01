"""Six exact sums where changing a large integer by one matters."""


def _power(base, count):
    """Use a balanced product of small constants to represent a large price."""
    if count == 1:
        return base
    half = count // 2
    return ("*", _power(base, half), _power(base, count - half))


def cases():
    m = 10**15
    c = m * m

    # (x-t)^2-1 is negative only at t. Here y=x up to t-1, then y=t-1
    # because the numerator is one short of the next multiple. The product
    # uses all 79 nodes and has just one nonzero contribution.
    t = m - 1
    tail = ("*", ("-", "x", "y"), ("*", "x", "x"))
    edge = ("if", "x", "<", 1, -2*t, t*t-1, ("*", _power(10000, 35), tail), 0)
    last = ("Last position one unit below a multiple", m, m-1, m-2, m,
            edge, 10**140 * t*t)

    # y = -x + floor((x-p)/m). Only x=p-1 and x=p give y=-p.
    # The two charges are -10**120-1 and 10**120, leaving exactly -1.
    p = 10**12 - 3
    gap = ("+", "x", "y")
    sign = ("+", ("*", 2, gap), 1)
    charges = ("+", ("*", _power(10000, 30), sign), gap)
    tie = ("if", "y", ">=", -1, -2*p, -p*p, charges, 0)
    cancellation = ("Opposite charges on a descending plateau", 10**12+17,
                    1-m, -p, m, tie, -1)

    # m=3k+1. Levels 0, 1, 2 have k, k+1, k positions. The test factors
    # as (y-1)(c*y+1). The outer levels contribute +k and -k, leaving
    # the sum of x+1 at x=k through 2k inclusive.
    k = (m-1)//3
    rate = ("if", "y", "<=", c, 1-c, -1, ("+", ("*", "x", "y"), 1), -1)
    middle = ("Adjacent levels at minus one and zero", m, 3, 1, m,
              rate, (k+1)*(3*k+2)//2)

    # The discriminant h^2-4 lies just below a square. Only 0 and h
    # satisfy x(x-h)+1 > 0. Both are multiples of three, so subtracting
    # one before division lowers each endpoint by exactly one.
    h = m - 1000
    cube = ("*", "y", ("*", "y", "y"))
    ends = ("if", "x", ">", 1, -h, 1, cube, 0)
    endpoints = ("Two endpoints with a nearly square discriminant",
                 h+1, k, -1, m-1, ends, (h//3-1)**3 - 1)

    # j is divisible by three. At j the numerator -m*j-2 has remainder
    # one. The next step skips the adjacent lower level entirely.
    j = m - 4
    target = -(m*j//3) - 1
    top = ("-", ("*", _power(-1000, 5), "x"), 2)
    residue = ("-", top, ("*", 3, "y"))
    missed = ("if", "y", "==", 0, 1, 1-target, 10000, 0)
    exact = ("if", "y", "==", 0, 1, -target, residue, missed)
    skipped = ("One reachable level beside a skipped level",
               m-2, -m, -2, 3, exact, 1)

    # y=floor(-x/2+(x-64)/m). The cube of x+2y contributes -8 for 32
    # early even positions, -1 for 64 odd positions and zero otherwise.
    # Removing y=-32 excludes x=62,63,64 with contributions -8,-1,0.
    scale = c//1024
    z = ("+", "x", ("*", 2, "y"))
    omit = ("if", "y", "!=", scale, 64*scale, c, ("*", z, ("*", z, z)), 0)
    short = ("Three ties at the change in rounding", 129, 1-m//2, -64, m,
             omit, -8*32 - 64 + 9)

    return last, cancellation, middle, endpoints, skipped, short
