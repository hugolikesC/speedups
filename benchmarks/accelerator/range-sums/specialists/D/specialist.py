"""Exact area of all blanks in a square gatefold proof run."""


def solve(bounds, expr):
    """Sum the designated gatefold layout using its triangular index set."""
    n = bounds[0][0]
    if not n:
        return 0

    height = expr[1]
    flap = expr[2][2][2]
    h = height[1][1] + height[2]
    w = h + 2 * flap[1]
    if n == 1:
        return h * w

    p = flap[2][1]
    # Row i has i+1 blanks of height h+2pi and mean width w+3pi.
    # After summing the cubic, keep the denominator until the final step.
    t = p * (n - 1)
    scaled = 3 * h * w + t * (6 * h + 4 * w + 3 * p + 9 * t)
    return n * (n + 1) * scaled // 6
