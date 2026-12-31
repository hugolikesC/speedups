"""Exact squared travel for a triangular sprite under a quarter turn."""


def solve(bounds, expr):
    """Use the triangle and the two displacement offsets in the supplied tree."""
    n = bounds[0][0]
    a = expr[1][1][1]
    b = expr[2][1][1]
    twice_last = 2 * (n - 1)
    # Six times the score factors by n*(n+1), including the empty triangle.
    return n * (n + 1) * (
        3 * (a * a + b * b) + twice_last * (twice_last + 1 - 3 * a - b)
    ) // 6
