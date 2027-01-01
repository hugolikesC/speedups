"""Signed floor controls for flat lines and one descending staircase."""


def cases():
    limit = 10**15
    k = (limit - 1) // 3
    shifted = ("+", "x", "y")

    # y = -limit is the double root. The shifted values are -limit to -1.
    square = ("*", shifted, shifted)
    exact = ("if", "y", "==", 1, 2*limit, limit**2,
             ("*", "y", square), 1)
    squares = limit * (limit + 1) * (2*limit + 1) // 6

    # One below a negative multiple gives -2. The last two positions
    # r and r+1 contribute -2 times the sum of x(x+1), or -4(r+1)^2.
    r = limit - 3
    pair = ("if", "x", "<=", 1, -2*r-1, r*(r+1),
            ("*", "y", ("*", "x", ("+", "x", 1))), 0)
    below = ("if", "y", "<", 0, 1, 1, pair, 19)

    # y = -k. Only this integer makes 1-(y+k)^2 strictly positive.
    # Starting at x = k leaves the sum of the cubes from 0 through k.
    cubes = ("if", "x", ">=", 0, 1, -k, ("*", shifted, square), 0)
    peak = ("if", "y", ">", -1, -2*k, 1-k*k, cubes, -1)

    # One above a multiple still gives y = -10^6. On the last position
    # y^2 replaces x+1, reducing the triangular sum by exactly one.
    n = 10**12 + 1
    rebate = ("if", "x", "!=", 0, 1, 1-n, ("+", "x", 1), ("*", "y", "y"))
    above = ("if", "y", "!=", 0, 10**9, limit, 0, rebate)

    # limit + 1 is divisible by seven, so 7*y + limit + 1 is exactly 0.
    # Excluding positions 7, 8 and 9 leaves 14 terms with mean x = 8.
    outside = ("if", "x", ">", 1, -16, 63, ("*", "y", ("-", "x", 6)), 0)
    seven = ("if", "y", "<=", 0, 7, limit+1, outside, 13)

    # limit = 3*k+1. The descending line takes -4, -5 and -6 for k
    # positions each, then -7 once. Charge x*y on the two root plateaus.
    down = ("if", "y", "==", 1, 10, 24, ("*", "x", "y"), ("*", "y", "y"))
    first = k * (k-1) // 2
    third = k * (5*k-1) // 2
    return (
        ("Double root at the coefficient limit", limit, 0, -limit, 1,
         exact, -limit * squares),
        ("One below a negative multiple", limit-1, 0, -limit, limit-1,
         below, -4*(r+1)**2),
        ("Single positive integer at the peak", 2*k+1, 0, 1-limit, 3,
         peak, (k*(k+1)//2)**2),
        ("One above a negative multiple", n, 0, 1-limit, 10**9,
         above, n*(n+1)//2-1),
        ("Exact tie after rounding down", 17, 0, -limit, 7,
         seven, -4*(limit+1)),
        ("Two separated plateaus and a final step", limit, -1, -limit, k,
         down, -4*first - 6*third + 25*k + 49),
    )
