"""Six exact controls for square discriminants in the rounded variable."""


def cases():
    n = 10**15
    x2 = ("*", "x", "x")
    y2 = ("*", "y", "y")

    # The roots are 1 and h. Every y is a multiple of n, so only the
    # last index hits a root. Its charge is h cubed minus that index.
    h = n * (n - 2)
    terminal = (
        "Skipped root and final hit", n, n, -n, 1,
        ("if", "y", "==", 1, -h-1, h, ("-", ("*", y2, "y"), "x"), -3),
        h**3 - 4*(n-1),
    )

    # The discriminant is one. The last two negative levels are -k and
    # -k-1. Their seven and six indices give two sums of consecutive x+1.
    k = n // 7
    adjacent = (
        "Adjacent roots on descending plateaus", n, -1, -1, 7,
        ("if", "y", "<=", 1, 2*k+1, k*(k+1), ("*", ("+", "x", 1), y2), 0),
        7*(7*k-3)*k*k + 3*(14*k+7)*(k+1)**2,
    )

    # (2y-1)(y-r) is negative for levels j from 1 through r-1.
    # Their three positions sum to 9j+15. Reverse the last contribution.
    r = 10**14 + 13
    last = 3*r + 3
    sign = ("if", "x", "==", 0, 1, -last, -1, 1)
    linear = (r-1)*r//2
    squares = (r-1)*r*(2*r-1)//6
    strict = (
        "Half-integer root and a strict upper endpoint", 3*r+8, 1, -4, 3,
        ("if", "y", "<", 2, -2*r-1, r, ("*", sign, ("*", "x", "y")), 0),
        9*squares + 15*linear - 2*last*(r-1),
    )

    # A negative square reaches zero only at 2j+1. Two consecutive
    # positions have that value under the two-thirds slope.
    j = 10**14
    root = 2*j + 1
    tangent = (
        "Double root on a two-position plateau", 6*j+11, 2, 1, 3,
        ("if", "y", ">=", -24, 48*root, -24*root**2, ("*", x2, "x"), 0),
        (3*j+1)**3 + (3*j+2)**3,
    )

    # At even and odd positions 2t and 2t+1, y is 1-3t and -1-3t.
    # Replace two squares by the corresponding levels in the full sum.
    length = 5*j + 9
    p, q = 1-3*j, -1-3*(j+3)
    except_roots = (
        "Two exceptions on a descending staircase", length, -3, 2, 2,
        ("if", "y", "!=", 7, -7*(p+q), 7*p*q, x2, "y"),
        length*(length-1)*(2*length-1)//6 - (2*j)**2 - (2*j+7)**2 + p + q,
    )

    # -s(3y+5)(2y-9) is positive at integer levels -1 through 4,
    # covering x=20 through 40. Cube sums are squared triangular numbers.
    s = 10**28
    rational = (
        "Two nonintegral roots with a large square discriminant", 113, 2, -47, 7,
        ("if", "y", ">", -6*s, 17*s, 45*s, ("*", x2, "x"), 2),
        820**2 - 190**2 + 2*(113-21),
    )
    return terminal, adjacent, strict, tangent, except_roots, rational
