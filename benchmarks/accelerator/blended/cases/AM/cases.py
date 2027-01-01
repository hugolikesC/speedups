"""Two different tests select the same position exactly once per sum."""


def cases():
    rows = []

    # A repeated root on y covers four positions, starting at x = 16.
    # The other test stops just after 16. Each value from -4 through 4
    # occurs four times in the ordinary squared charge.
    early = ("if", "x", "<", 0, 1, -17, ("+", "x", 1), 0)
    zero = ("if", "y", "==", 1, 0, 0, 5, 0)
    expr = ("+", ("*", "y", "y"), ("*", early, zero))
    rows.append(("First zero in a plateau", 36, 1, -16, 4, expr, 8 * 30 + 17 * 5))

    n = 10**15
    j = n - 3
    k = (j + 1) // 2
    # The closed window ends at odd j, where ceil(x/2) first reaches k.
    window = ("if", "x", "<=", 1, 5 - 2*j, j*(j-5), ("*", "x", "x"), 0)
    high = ("if", "y", ">=", 0, 1, -k, "y", 0)
    rows.append(("Upper endpoint and first full unit", n, 1, 1, 2,
                 ("*", window, high), j*j*k))

    # floor((-x-1)/d) = -1 - floor(x/d). The last qualifying y is
    # -712 at j, also the first x after the strict time threshold.
    d = 10**12 + 39
    j = 712*d - 1
    high = ("if", "y", ">=", 0, 1, 712, ("*", "x", "y"), 0)
    late = ("if", "x", ">", 0, 1, 1-j, high, 0)
    rows.append(("Final unit before a long downward step", n-1, -1, -1, d,
                 ("+", "x", late), (n-1)*(n-2)//2 - 712*j))

    # The second condition changes at a skipped y value. The rates
    # multiplying y cubed are -3 before j, -6 at j and 8 at the last x.
    # Since y = n*(x+1), the first j cubes sum to n cubed times
    # the square of the j-th triangular number.
    j = n - 2
    threshold = n*(j+1) + 1
    late = ("if", "x", ">=", 1, 1-j, -j, 2, 1)
    low = ("if", "y", "<", 0, 1, -threshold, -3, 4)
    cube = ("*", ("*", "y", "y"), "y")
    expr = ("*", ("*", late, low), cube)
    answer = n**3 * (-3*(j*(j+1)//2)**2 - 6*(j+1)**3 + 8*n**3)
    rows.append(("One double rate before a skipped threshold", n, n, n, 1,
                 expr, answer))

    # Two eligible dates are five steps apart. Their rounded levels
    # differ by two, so only the first date earns the adjustment.
    j = 10**12 + 1
    k = 4 * 10**11
    dates = ("if", "x", "==", 1, -2*j-5, j*(j+5), ("-", "y", "x"), 0)
    level = ("if", "y", "!=", 0, 1, -k, 0, dates)
    rows.append(("Only one of two dates matches", j+10, 2, 0, 5, level, k-j))

    # The open time window contains j-8 through j. The closed band
    # k-7 through k begins at j as the rounded line falls from k+1.
    # Eight ordinary charges precede the one joint charge.
    j = 10**14
    k = -3*j//4
    band = ("if", "y", ">=", -1, 2*k-7, -k*(k-7), ("+", "x", "y"), 1)
    window = ("if", "x", "<", 1, 8-2*j, (j-9)*(j+1), band, 0)
    rows.append(("Open window meets descending band", 2*j+1, -3, 1, 4,
                 window, 8+j+k))
    return tuple(rows)
