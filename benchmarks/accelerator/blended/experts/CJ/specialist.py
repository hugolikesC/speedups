"""Sum the swept area of descending banner baselines in constant work.

The floor residuals repeat every d positions, with d in {8, 12, 16}.
One integer product computes all their prefix sums for a period.
"""

from math import isqrt


# Each 16-bit lane holds one column, with column zero at the low end.
_ONES = ((1 << 256) - 1) // 65535
_RAMP = 0x000F_000E_000D_000C_000B_000A_0009_0008_0007_0006_0005_0004_0003_0002_0001_0000
_PREFIX = _ONES << 16
_LOW3 = 7 * _ONES
_LOW4 = 15 * _ONES


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, width, shift = expr
    top = -shift[5]
    # The first title is at column 3 or later. These rows exceed the top.
    if n <= 3:
        if width[3]:
            cover = normal = width[7]
        else:
            cover, normal = width[6], width[7][7]
        area = cover * (b // d - top)
        if n > 1:
            area += normal * ((b + a) // d - top)
        if n == 3:
            area += normal * ((b + 2*a) // d - top)
        return area

    if width[3] == 0:
        cover, width = width[6], width[7]
        normal = width[7]
        extra = (cover - normal) * (b // d - top)
    else:
        normal = width[7]
        extra = 0

    # Both titles are at or above the top. Even at column 23 the row
    # is at least floor(28 - 23*15/16) = 6. Only charge the extra width.
    roots = -width[4]
    gap = isqrt(roots * roots - 4 * width[5])
    first = (roots - gap) // 2
    if first < n:
        high = (b + a*first) // d - top
        second = first + gap
        if second < n:
            high += (b + a*second) // d - top
        extra += (width[6] - normal) * high

    # Lane i holds (b + a*i) % d. For d = 12, reduce the intercept and
    # use the positive step a+12. Then 0 <= z <= 146 in each lane, so
    # floor(171*z/2048) = floor(z/12) and 171*z fits in 16 bits.
    if d == 12:
        z = (b % 12) * _ONES + (a + 12) * _RAMP
        residues = z - 12 * (((171*z) >> 11) & _LOW4)
    else:
        # b >= 28*d keeps every lane nonnegative, avoiding borrows.
        residues = (b * _ONES + a * _RAMP) & (_LOW3 if d == 8 else _LOW4)

    # Multiplication by shifted ones sums the preceding lanes. Even the
    # largest prefix fits in a byte, so no carries cross lane boundaries.
    prefix = residues * _PREFIX
    upper = b - top*d
    if n <= 16:
        # All rows fit in the packed lanes and exceed the top.
        area = n * (2*upper + a*(n-1)) // 2 - ((prefix >> (16*n)) & 255)
        return normal * (area // d) + extra

    # Sum y-top over the initial positive run. For any prefix of length m,
    # subtract the residues from the arithmetic series before dividing.
    fall = -a
    period = (prefix >> (16*d)) & 255
    stop = (upper - d) // fall + 1
    if stop > n:
        stop = n
    q, r = divmod(stop, d)
    area = stop * (2*upper - fall*(stop-1)) // 2
    area -= q * period + ((prefix >> (16*r)) & 255)

    # The bottom shift starts when b + a*x < bottom*d, including negative
    # nonmultiples. Its sign reverses both the series and residue terms.
    if stop < n:
        lower = b + shift[7][5]*d
        start = lower // fall + 1
        if start < n:
            q0, r0 = divmod(start, d)
            q1, r1 = divmod(n, d)
            area += (n-start) * (fall*(n+start-1) - 2*lower) // 2
            area += (q1-q0)*period + ((prefix >> (16*r1)) & 255)
            area -= (prefix >> (16*r0)) & 255
    return normal * (area // d) + extra
