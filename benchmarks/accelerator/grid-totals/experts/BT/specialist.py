"""Exact preview totals for the three textile swatches in this application.

The twelve signed rules give three bounds on absolute deviations from
the two midpoints. Both the region and the offered rectangle are symmetric
under independent reflections of the axes. This removes all the odd powers
of either centered coordinate, including every cubic term.
"""


def solve(width, height, rules, c, cubic, fourth):
    """Sum a generated job with at most three cubic calls and no quartics."""
    if not width or not height:
        return 0

    # The first two bounds have opposite center shifts and sum to 8 units.
    p, q, rhs = rules[0]
    p //= 2
    q //= 2
    unit = (rhs + rules[1][2]) // 8
    s, t = c[7], c[8]
    if width > height:
        width, height, p, q, s, t = height, width, q, p, t, s

    # In doubled coordinates z = 2*x-(width-1), r = 2*y-(height-1),
    # put X = p*abs(z) and Y = q*abs(r). The upper bound is
    # Y <= min((9*unit-X)/3, 4*unit-X, 9*unit-3*X).
    # No clipping in y is necessary once width <= height. The pick
    # lengths differ by less than 0.4%, so with proportional tolerance
    # 3*unit <= .36*(p+q)*(height-1) <= q*(height-1). At the fixed
    # minimum tolerance even the first omitted abs(r), height+1,
    # exceeds 3*unit/q.
    #
    # Let a = width+1, b = height+1. Eight times the phase cost is
    # (a+z)(b+r)(s*(a+z)+t*(b+r)). Keep its even part. At a given z
    # there are m consecutive centered r values spaced by two, with
    # sum of squares m*(m*m-1)/3. The contribution scaled by 24 is
    # m*(A+B*z*z+C*m*m). Only a cubic floor sum is needed.
    a, b = width + 1, height + 1
    C = t * a
    B = 3 * s * b
    A = 3 * a * b * (s * a + t * b) - C
    odd = height & 1
    total = 0
    if width & 1:
        m = 2 * ((3 * unit + (0 if odd else q)) // (2 * q)) + odd
        total = m * (A + C * m * m)

    # Pair each positive z with -z. The active inequalities switch
    # at X = 3*unit/2 and 5*unit/2. Equality can use either side.
    z = 1 + (width & 1)
    last = min(width - 1, 3 * unit // p)
    if z > last:
        return total // 24
    for end, slope, cap, period, drop in (
        (3 * unit // (2 * p), p, 9 * unit, 3, 1),
        (5 * unit // (2 * p), p, 4 * unit, 1, 1),
        (last, 3 * p, 9 * unit, 1, 3),
    ):
        n = (min(end, last) - z + 2) // 2
        if n <= 0:
            continue
        # For z+2*j we need d*abs(r) <= cap-slope*(z+2*j).
        # Pair +/- r and count a center only when height is odd.
        # Thus m = 2*floor((offset-slope*j)/d) + odd.
        d = period * q
        offset = (cap - slope * z + (0 if odd else d)) // 2
        if n <= 2:
            m = 2 * (offset // d) + odd
            value = m * (A + B * z * z + C * m * m)
            if n == 2:
                m = 2 * ((offset - slope) // d) + odd
                value += m * (A + B * (z + 2)**2 + C * m * m)
        elif n <= q and 0 <= offset % q + (n - 1) * (drop * q - slope) < q:
            # Nearly equal pick lengths often yield the exact same
            # staircase as the simple slope -drop/period. The affine
            # remainder stays in [0,q) if both endpoints do. Then
            # floor((offset-slope*j)/d) = (h-drop*j)//period.
            # With distinct pick lengths the remainder moves by at
            # least one per step, so this cannot hold beyond q terms.
            h = offset // q
            value = 0
            square = B * period * period + 3 * C * drop * drop
            cross = 2 * B * period * drop
            for i in range(period):
                # Within this residue class write u = 2*k-(g-1).
                # Coordinates Z+period*u and M-drop*u cancel odd powers.
                g = (n - 1 - i) // period + 1
                Z = z + 2 * i + period * (g - 1)
                M = 2 * ((h - drop * i) // period) + odd - drop * (g - 1)
                value += g * M * (A + B * Z * Z + C * M * M)
                value += (g * (g * g - 1) // 3) * (square * M - cross * Z)
        else:
            base = A + B * z * z
            linear = 4 * B * z
            weights = (
                odd * (base + C), odd * linear, 2 * base + 6 * odd * C,
                4 * odd * B, 2 * linear, 12 * odd * C,
                0, 8 * B, 0, 8 * C,
            )
            value = cubic(n, -slope, offset, d, weights)
        total += 2 * value
        z += 2 * n
        if z > last:
            break
    return total // 24
