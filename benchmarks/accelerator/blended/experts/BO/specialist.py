"""Count squared tap errors by whole levels of delay.

For a drift of s units per tap and d units per millisecond, each delay
lasts about d/s taps. Here d is a multiple of s or one unit either side
after reducing the 4/10 case. One residue class of delays can therefore
have one extra or one fewer tap. Two cubic sums cover any horizon.
"""

from math import isqrt


def _levels(h, width, sign, residue, s):
    """Signed sum of complete squared-delay charges from level 0 up to h."""
    value = width * h * (h - 1) * (2*h - 1)
    if sign:
        # Exceptional levels are residue + s*j. The polynomial for the
        # sum of their squares also extends to negative counts, so the
        # difference between successive prefixes works on both sides of 0.
        m = (h + s - 1 - residue) // s
        value += sign * m * (6*residue*residue + (m-1)*s*(6*residue + (2*m-1)*s))
    return value // 6


def solve(n, a, b, d, expr, total):
    start = -expr[5]
    if n <= start:
        return 0

    # Through index 13 even the fastest drift leaves at least 23 ms,
    # outside every opening window. At most six taps use this path.
    if n <= start + 6:
        pos = b + a*start
        charge = 0
        for _ in range(n - start):
            y = pos // d
            charge += y*y
            pos += a
        return charge

    s = -a
    if s == 4 and d == 10:
        # Dropping the low bit of b preserves the floor on every tap.
        s, b, d = 2, b // 2, 5

    # The number of taps at level h equals the difference between
    # floor((b-d*h)/s) and floor((b-d*(h+1))/s). If d = width*s + 1,
    # the longer level occurs at h = b mod s. With a minus one, the
    # shorter level occurs at h = -b-1 mod s.
    width = (d + 1) // s
    sign = d - width*s
    residue = (b if sign > 0 else -b-1) % s if sign else 0

    # At any cut, add the taps remaining at its current level to the
    # complete levels below it. Subtracting two such values gives the
    # sum on the intervening taps. Count-in ends above every tolerance.
    y, rem = divmod(b - s*start, d)
    charge = _levels(y, width, sign, residue, s) + (rem // s + 1)*y*y
    score = expr[7]
    if score[1] == "x":
        change = -score[5]
        if n <= change:
            score = score[6]
        else:
            # At the change the delay is still at least 11 ms. Apply the
            # narrow window throughout, refunding only the taps that had
            # already reached the wider tolerance before the change.
            y, rem = divmod(b - s*change, d)
            opening = -score[6][5]
            if y*y <= opening:
                charge += _levels(y, width, sign, residue, s) + (rem // s + 1)*y*y
                charge -= _levels(isqrt(opening)+1, width, sign, residue, s)
            score = score[7]

    radius = isqrt(-score[5])
    y, rem = divmod(b - s*n, d)
    if y <= radius:
        # Stop charging positive delays when the first on-time level starts.
        charge -= _levels(radius+1, width, sign, residue, s)
        if y >= -radius:
            return charge
        # Resume only below the inclusive negative edge.
        charge += _levels(-radius, width, sign, residue, s)
    return charge - _levels(y, width, sign, residue, s) - (rem // s + 1)*y*y
