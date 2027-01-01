"""Exact checks for floor lines that jump across equality levels."""


def cases():
    rows = []
    limit = 10**15

    # y = limit*(x+1). The last step misses top-1 and lands exactly
    # on top. Only the final term contributes x*y*y instead of -x.
    top = limit**2
    charge = ("*", "x", ("*", "y", "y"))
    endpoint = ("if", "y", "==", 0, -1, top, charge, ("-", 0, "x"))
    expr = ("if", "y", "==", 0, 1, 1-top, 777, endpoint)
    answer = (limit-1)*top**2 - (limit-1)*(limit-2)//2
    rows.append(("Last jump to the largest level", limit, limit, limit, 1,
                 expr, answer))

    # Every four positions give -1,-4,-7,-10 shifted by -13 per block.
    # The repeated root lies strictly between two consecutive blocks.
    blocks, h = 3*10**13 + 7, 10**13
    n, cut = 4*blocks, 4*(h+1)
    root = -13*h - 11
    rate = ("if", "y", "<=", 0, 1, -root, 19, -5)
    expr = ("if", "y", "!=", 1, -2*root, root**2, ("+", "y", rate), 0)
    answer = -22*blocks - 26*blocks*(blocks-1) + 19*(n-cut) - 5*cut
    rows.append(("Missing double root on a falling line", n, -13, -1, 4,
                 expr, answer))

    # A negative quadratic has adjacent roots limit-1 and limit.
    # Only limit is 1 modulo 3, so just one square is replaced.
    n, hit = limit//2, (limit-1)//3
    expr = ("if", "y", "==", -1, 2*limit-1, -(limit-1)*limit,
            ("-", "y", "x"), ("*", "x", "x"))
    answer = n*(n-1)*(2*n-1)//6 - hit**2 + limit-hit
    rows.append(("Only the higher root occurs", n, 3, 1, 1, expr, answer))

    # At indices 3h+1 and 3h+2 the values are -7h-2 and -7h-5.
    # Both roots are skipped. Sum the cubes on either side separately.
    h = 10**13
    n, cut, root = 9*10**13 + 11, 3*h + 2, -7*h - 3
    side = ("if", "y", "<", 0, 1, -root, 4, -3)
    factor = ("if", "y", "==", 1, 1-2*root, root*(root-1), 0, side)
    expr = ("*", factor, ("*", "x", ("*", "x", "x")))
    answer = 4*(n*(n-1)//2)**2 - 7*(cut*(cut-1)//2)**2
    rows.append(("Two skipped roots in one step", n, -7, 1, 3, expr, answer))

    # y = 2*x - ceil(x/d). At d-1,d,d+1,d+2 it visits limit plus
    # -3,-1,0,2. The two absent levels flank a two-position bonus.
    n, d = limit-17, limit//2
    base = ("if", "y", "!=", 1, 1-2*limit, (limit-2)*(limit+1), 1, -7)
    bonus = ("if", "y", ">=", 0, 1, 1-limit,
             ("if", "x", "<=", 0, 1, -d-1, "y", 0), 0)
    rows.append(("Skipped levels flank a unit step", n, limit-1, 0, d,
                 ("+", base, bonus), n + 2*limit - 1))

    # At x=99 the numerator is -1, hence y=-1. Next y is 4.
    # There are 99 lower positions, one hit, no zero and 97 positives.
    side = ("if", "y", ">", 0, 1, 0, 3, -2)
    hit = ("if", "y", "==", 0, 1, 1, "x", side)
    expr = ("if", "y", "==", 0, 1, 0, 321, hit)
    rows.append(("Step from minus one over zero", 197, 17, -17*99-1, 4,
                 expr, -2*99 + 99 + 3*97))
    return tuple(rows)
