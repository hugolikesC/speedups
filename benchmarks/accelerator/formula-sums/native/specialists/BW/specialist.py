"""Sum layouts with at most cap seats, then remove those below sold.

For r rear sections the maximum front count is the least of n, depth - r
and floor((limit - b*r)/a). Here depth counts whole sections and b > a,
so these bounds take over in that order. On the last stretch, each residue
class of r modulo a/gcd(a,b) gives an arithmetic progression of front counts.
There are at most eight such classes for the supplied section sizes.

This uses one mandatory section of each type and the given two-metre spacing.
"""

from math import gcd


def _strip(count, rear, front, step, drop, a, b, gap):
    # Sum over front counts 1..m for a fixed rear count r. Six times that
    # sum is m * (a*(m+1)*(2*m+1+3*gap) + 6*b*r*(r+m+1+gap)).
    # Along the strip this is cubic. Center the index at its midpoint,
    # doubling all coordinates to keep even-length strips integral.
    m = 2 * front - (count - 1) * drop
    r = 2 * rear + (count - 1) * step
    g = gap + 1
    center = m * (a * (m + 2) * (m + 3 * g - 2) + 3 * b * r * (m + r + 2 * g))
    if count == 1:
        return center

    # In 24 times the sum for a row, substitute m - drop*t, r + step*t.
    # Odd powers cancel. The coefficient of t**2 is 3*bend and the mean
    # of t**2 over 1-count, 3-count, ..., count-1 is (count**2-1)/3.
    bend = a * drop * drop * (m + g) + b * (
        step * step * m + drop * drop * r - 2 * step * drop * (m + r + g)
    )
    return count * (center + (count * count - 1) * bend)


def total(params) -> int:
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    a, b, gap = params["small"], params["large"], params["gap"]
    depth = (params["depth"] - gap) // 2
    common = gcd(a, b)
    step, drop = a // common, b // common

    result = 0
    for limit, sign in ((params["cap"], 1), (params["sold"] - 1, -1)):
        # The last usable rear count leaves room for one front section.
        end = min(h, depth - 1, (limit - a) // b)
        if end < 1:
            continue
        full = max(0, min(end, depth - n, (limit - a * n) // b))
        # Filling the available depth costs a*depth + (b-a)*rear seats.
        slant = max(full, min(end, (limit - a * depth) // (b - a)))
        if full:
            result += sign * _strip(full, 1, n, 1, 0, a, b, gap)
        if slant > full:
            result += sign * _strip(
                slant - full, full + 1, depth - full - 1, 1, 1, a, b, gap
            )

        # Adding step rear sections costs exactly drop front sections.
        for rear in range(slant + 1, min(end, slant + step) + 1):
            count = (end - rear) // step + 1
            front = (limit - b * rear) // a
            result += sign * _strip(count, rear, front, step, drop, a, b, gap)
    return result // 24
