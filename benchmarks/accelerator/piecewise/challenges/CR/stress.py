"""Eight exact totals for distinct quadratic roots less than one unit apart."""

from math import prod


def _guard(op, k, a, b, c, yes, no):
    # Expand a*t*t + b*t + c with t = x - k.
    return ("if", op, a, b - 2*a*k, (a*k - b)*k + c, yes, no)


def cases():
    full = 10**15
    x = "x"

    # Only zero is visited. The other root is 1 / 10**30.
    origin = _guard("<=", 0, 10**30, -1, 0, -37, 91)

    # At one the cost changes from -8 to 12.
    pinpoint = _guard("<", 1, 5*10**29, 0, -1,
                      ("-", 17, ("*", 5, x)), ("-", x, 9))

    # For integer t, t*(1-t) is never positive.
    vacant = _guard(">", 300_000_000_000_000, -11, 11, -1,
                    1_000_000, ("*", -7, x))

    # The roots are u - 1/2 and u. Only u contributes.
    u = 707_106_781_186_547
    upper = _guard("==", u, 2, 1, 0, ("*", x, x), 0)

    # The roots are v and v + 1 / 10**8. At v replace 3*v+7 by -2*v.
    v = 10**11 - 1
    lower = _guard("!=", v, -(10**8), 1, 0,
                   ("+", ("*", 3, x), 7), ("*", -2, x))

    # Of the two singleton matches, only the one at end-1 is in range.
    end = 447_213_595_499_957
    square = ("*", x, x)
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    last = _guard(">=", end - 1, -5, 0, 1, eighth, -3)
    endclip = _guard(">=", end, -5, 0, 1, -777, last)

    # Overlapping real intervals have disjoint integer matches at k and k+1.
    k = 999_999
    a = 10**18
    first = _guard("<=", k, a, 1-a, 0, 5, 2)
    second = _guard("<=", k+1, a, a-1, 0, -4, 3)
    overlap = ("*", ("+", x, 1), ("*", first, second))

    # Negate only the term at h. The ninth falling factorial has forward
    # difference nine times the eighth, so the background sum telescopes.
    h = 350_000_000_000_007
    falling = x
    for i in range(1, 8):
        falling = ("*", falling, ("-", x, i))
    reverse = ("*", falling, _guard(">", h, -7, 2, 1, -1, 1))

    n = full - 3
    m = full - 1
    p = full - 7
    r = full - 37
    return (
        ("origin", 1, origin, -37),
        ("pinpoint", full, pinpoint, full*(full-1)//2 - 9*full + 20),
        ("vacant", n, vacant, -7*n*(n-1)//2),
        ("upper", full, upper, u*u),
        ("lower", m, lower, 3*m*(m-1)//2 + 7*m - 5*v - 7),
        ("endclip", end, endclip, (end-1)**8 - 3*(end-1)),
        ("overlap", p, overlap, 3*p*(p+1) + 9*(k+1) - 14*(k+2)),
        ("reverse", r, reverse, prod(r-i for i in range(9))//9
         - 2*prod(h-i for i in range(8))),
    )
