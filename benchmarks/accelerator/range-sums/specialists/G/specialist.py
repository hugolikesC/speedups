"""Exact retained volume for the three nested frame catalogue indices."""


def solve(bounds, expr):
    """Sum all compatible double mats using their four nonnegative gaps."""
    n = bounds[0][0]
    if n == 0:
        return 0

    _, upper, lower = expr
    a, b = upper[1], lower[1]
    _, board, top = upper[2]
    bottom = lower[2][2]
    bw, bh = board[1][1], board[2][1]
    tw, th = top[1][1], top[2][1]
    lw, lh = bottom[1][1], bottom[2][1]
    combined = a + b
    base = combined * bw * bh - a * tw * th - b * lw * lh
    if n == 1:
        return base

    # A rectangle at x adds p*(w+h+p)*x + p*p*x*(x-1) to w*h.
    # The outside and two openings use 3, 2 and 1 gaps respectively.
    p = board[1][2][1]
    linear = (3 * combined * (bw + bh + p)
              - 2 * a * (tw + th + p) - b * (lw + lh + p))
    quadratic = 6 * a + 10 * b

    # Factor the binomial counts C(n+2,3), C(n+2,4) and C(n+2,5)
    # over a common denominator. Only the completed sum is divided.
    weighted = 20 * base + (n - 1) * p * (5 * linear + (n - 2) * p * quadratic)
    return n * (n + 1) * (n + 2) * weighted // 120
