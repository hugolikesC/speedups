"""Count blank raster pixels by summing two tapered strips of extra width.

The base width is twice the margin. At each end, excess padding falls
toward the middle. The two strips start at opposite ends because the
shift decreases, and neither crosses the middle sheet. Heights are
8, 11 and 14 inches, so each change adds three inches to a suffix.
"""


def _strip(z, step, d):
    """Sum the positive part of (z - step*i)//d over i >= 0."""
    if z < d:
        return 0
    # Extra column k covers 1 + (z - k*d)//step sheets, k = 1..q.
    # Twice the sum of the division remainders is q*(step-1) exactly
    # for step 1, and within one for step 2 since odd d alternates parity.
    # After adding one the numerator is at most two above the exact
    # multiple of four for step 2, or one above a multiple of two for 1.
    q = z // d
    return (q * (2*z + step + 1 - d*(q+1)) + 1) // (2*step)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, height, padding = expr
    overview = -height[5]
    later = height[7]
    tall = 0 if type(later) is int else n + later[5]
    # Permit a shorter prefix of a fixed stack as well.
    if overview > n:
        overview = n
    if tall < 0:
        tall = 0
    base = padding[6]
    area = base * (11*n + 3*(tall - overview))
    step = -a
    offset = (base // 2) * d

    # At the front all surplus columns have height at least 8.
    # Those surviving the overview run gain three more inches.
    front = b - offset
    if front >= d:
        area += 8 * _strip(front, step, d)
        area += 3 * _strip(front - step*overview, step, d)
        if front - step*n >= d:
            area -= 11 * _strip(front - step*n, step, d)

    # Reverse the back strip with -floor(t/d) = floor((d-1-t)/d).
    # Only the first tall sheets in this reversed order are foldouts.
    back = step*(n-1) - b + d - 1 - offset
    if back >= d:
        if tall:
            area += 14 * _strip(back, step, d)
            area -= 3 * _strip(back - step*tall, step, d)
        else:
            area += 11 * _strip(back, step, d)
    return area * (height[6] // 8)
