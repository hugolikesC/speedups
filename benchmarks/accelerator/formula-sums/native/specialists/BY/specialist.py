"""Sum finished areas by subtracting two prefixes of board lengths.

For a base B, usable lengths lie in [2B, 3B]. Sum the upright lengths for
boards through 3B and subtract those through 2B - 1. The generated cut is
half the shortest usable board rounded down. With the given pitch of
4 to 6 mm, the lower prefix starts at zero and the upper one is positive.

Each unsaturated prefix has at most six residue classes because the stock
pitch is at most six. The work is independent of both grid dimensions.
"""

from math import gcd


def _prefix(stop, offset, rise, pitch, step, upright):
    """Twice the upright sum for counts k = 1 + (offset + rise*y)//pitch."""
    g = gcd(pitch, rise)
    period = pitch // g
    dk = rise // g
    # Within one residue class the count and the sum of the first and
    # last upright lengths are affine. Their product is twice the row sum.
    dv = pitch * dk - 2 * step * period
    result = 0
    for y in range(min(stop, period)):
        k = 1 + (offset + rise * y) // pitch
        v = 2 * (upright - step * y) + pitch * (k - 1)
        m = 1 + (stop - 1 - y) // period
        linear = m * (m - 1) // 2
        result += v * (m * k + linear * dk)
        if dv:  # Zero for the lower threshold, whose rise is twice step.
            squares = linear * (2 * m - 1) // 3
            result += dv * (k * linear + dk * squares)
    return result


def total(params) -> int:
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    first = params["stock"] - params["kerf"]
    cut, step, pitch = params["cut"], params["step"], params["pitch"]
    last = first + pitch * (n - 1)
    upright = first - cut

    # Drop bases too long even for the final board. Now the lower
    # prefix always excludes that board, so it never needs clipping.
    h = min(h, 1 + (last - 2 * cut) // (2 * step))
    if h == 1:
        k = min(n, 1 + (3 * cut - first) // pitch)
        return params["width"] * k * (2 * upright + pitch * (k - 1)) // 2

    # From split onward the upper prefix spans all n boards. Multiply
    # the rectangle size by the sum of two opposite corner lengths.
    split = min(h, max(0, 1 + (last - 3 * cut - 1) // (3 * step)))
    twice = n * (h - split) * (first + last - 2 * cut - step * (split + h - 1))
    if split:
        twice += _prefix(split, 3 * cut - first, 3 * step, pitch, step, upright)
    twice -= _prefix(h, 2 * cut - 1 - first, 2 * step, pitch, step, upright)
    return twice * params["width"] // 2
