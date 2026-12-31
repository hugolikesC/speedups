"""Exact totals with one omitted charge near the end of each long run."""

from math import comb, factorial


def cases():
    n = 10**15
    scale = n + 1
    one_based = ("+", "x", 1)
    terminal = ("if", "!=", 0, scale, 1-n*n, ("*", one_based, one_based), 0)

    t = n - 3
    tangent = ("if", "<", -1, 2*t, -t*t, -7, 0)

    end = n - 4
    r = end - 6
    line = ("-", ("*", 3, "x"), 5)
    outside = ("if", "==", 1, -r-end, r*end, 0, line)
    line_sum = 3*end*(end-1)//2 - 5*end

    # Each test vanishes on two adjacent integers. Only k is common.
    k = n - 8
    left = ("if", ">", 1, 1-2*k, k*(k-1), 1, 0)
    either = ("if", ">", 1, -2*k-1, k*(k+1), 1, left)
    overlap = ("*", ("-", "x", 3), either)

    # Two thresholds separated by 2 / scale leave a single integer uncovered.
    j = n - 5
    before = ("if", ">=", 0, -scale, scale*j-1, 8, 0)
    after = ("if", "<=", 0, -scale, scale*j+1, 8, 0)

    # One square really vanishes. Its neighbor has minimum one.
    h = n - 9
    real = ("if", ">", 1, -2*h, h*h, "x", 0)
    near = ("if", "!=", 1, -2*(h+1), (h+1)**2+1, real, 0)

    length = n - 9
    u = length - 4
    falling = "x"
    for offset in range(1, 8):
        falling = ("*", falling, ("-", "x", offset))
    eighth = ("if", "!=", 1, 3-u, -3*u, falling, 0)

    return (
        ("terminal", n, terminal, (n-1)*n*(2*n-1)//6),
        ("tangent", n-1, tangent, -7*(n-2)),
        ("outside", end, outside, line_sum - (3*r-5)),
        ("overlap", n, overlap, n*(n-1)//2 - 3*n - (k-3)),
        ("slit", n-2, ("+", before, after), 8*(n-3)),
        ("neighbor", n-3, near, (n-3)*(n-4)//2 - h),
        ("eighth", length, eighth, factorial(8)*(comb(length, 9)-comb(u, 8))),
        ("alone", 1, ("if", ">", 10**30, 0, 0, 1_000_000, 0), 0),
    )
