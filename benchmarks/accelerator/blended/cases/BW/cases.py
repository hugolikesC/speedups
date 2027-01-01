"""Exact sums near large negative vertices of integer quadratics."""


def cases():
    rows = []
    bound = 10**15
    square = ("*", "y", "y")

    # y = -x-1 reaches the double root -bound only at the final index.
    # Its cubic replaces the last term of the ordinary index sum.
    expr = ("if", "y", "==", 1, 2*bound, bound**2, ("*", "y", square), "x")
    answer = (bound-1)*(bound-2)//2 - bound**3
    rows.append(("Double root on the final step", bound, -1, -1, 1, expr, answer))

    # Each negative level persists for four positions. Strict inequality
    # keeps offsets -(r-1) through r-1 about -h. Opposite offsets cancel
    # the linear term of the square, leaving two sums of squares.
    n, h, r = 98*10**13, 2*10**14, 38*10**12 + 1
    expr = ("if", "y", "<", 1, 2*h, h*h-r*r, square, 5)
    active = 4*(2*r-1)
    answer = active*h*h + 8*(r-1)*r*(2*r-1)//6 + 5*(n-active)
    rows.append(("Strict interval with four visits per level", n, -1, -1, 4,
                 expr, answer))

    # -(y+h)(y+h+1) has its maximum halfway between two integer
    # levels. Only those adjacent levels are nonnegative.
    n, h = bound-127, bound-4096
    j = bound-h
    expr = ("if", "y", ">=", -1, -2*h-1, -h*(h+1), ("*", "x", "y"), "x")
    answer = n*(n-1)//2 - (j-1)*(h+2) - j*(h+1)
    rows.append(("Concave peak between adjacent levels", n, 1, -bound, 1,
                 expr, answer))

    # Adjacent constants isolate (y+h)^2 = r^2. On this line -y runs
    # through 3k and 3k+2. Only h-r occurs, at the odd index 2k+1.
    n, h, r = 5*10**14, 3*10**14, 3*10**13 + 1
    edge = h*h-r*r
    hit = 2*((h-r-2)//3)+1
    inner = ("if", "y", ">", 1, 2*h, edge+1, ("*", "x", square), 0)
    expr = ("if", "y", "<=", 1, 2*h, edge, inner, 0)
    rows.append(("Two thresholds one unit apart", n, -3, 0, 2,
                 expr, hit*(h-r)**2))

    # The test is scale*(y+h)^2 - 1. The entire level -h and only
    # that level takes the product branch. Its indices are consecutive.
    n, h, scale, width = bound-1, 10**9, 10**12, 123457
    first = bound - h*width
    expr = ("if", "y", ">", scale, 2*scale*h, scale*h*h-1,
            2, ("*", "x", "y"))
    answer = 2*(n-width) - h*width*(2*first+width-1)//2
    rows.append(("Wide plateau under a scaled square", n, 1, -bound, width,
                 expr, answer))

    # The line skips -h but reaches both neighbors at x=86 and 87.
    # The two exceptional levels sum to -2h.
    n, h = 173, bound-173
    expr = ("if", "y", "!=", -1, -2*h, 1-h*h, 1, "y")
    rows.append(("Symmetric ties around a skipped vertex", n, 2, -bound, 1,
                 expr, n-2-2*h))
    return tuple(rows)
