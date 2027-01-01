"""Sum two declining tails of squared clock errors, one in reverse time.

For step k > 0 let H(z) sum max(0, floor((z-k*i)/d))**2 for i >= 0.
Increasing a squared error from j-1 to j adds 2*j-1. Exactly
1 + floor((z-d*j)/k) days reach level j for 1 <= j <= m = z//d.
The polynomial part uses sum(2*j-1)=m**2 and
sum(j*(2*j-1))=m*(m+1)*(4*m-1)//6. Only the weighted rounding
residues r_j = (z-d*j) % k remain. Their period is at most 7.
"""

from math import gcd, isqrt


# For the reduced steps (k, d % k), each row holds (U(r), V(r)) in
# residue order. These are arithmetic constants from the identities
# U(r+d)-U(r) = 6*(2*r+1-k),  V(r+d)-V(r) = (U(r)+U(r+d))/2
# with indices modulo k, sum(U)=0 and V(0)=0. Consequently the change
# in j*U(r_j)+V(r_j) is -3*(2*j-1)*(2*r_j+1-k), exactly the centered
# residue correction in 6*k*H. Only the endpoints are needed.
_PERIOD = {
    (1, 0): ((0, 0),),
    (2, 1): ((3, 0), (-3, 0)),
    (3, 1): ((8, 0), (-4, 2), (-4, -2)),
    (3, 2): ((4, 0), (4, -4), (-8, -2)),
    (5, 1): ((24, 0), (0, 12), (-12, 6), (-12, -6), (0, -12)),
    (5, 2): ((12, 0), (12, -12), (-12, 0), (0, -6), (-12, -12)),
    (7, 2): ((24, 0), (24, -24), (-12, 6), (0, -12), (-24, -12), (0, -12), (-12, -30)),
    (7, 3): ((12, 0), (24, -18), (12, -36), (-24, -6), (0, -6), (0, -30), (-24, -30)),
    (7, 5): ((12, 0), (0, -18), (24, -18), (0, -18), (12, -36), (-24, -6), (-24, -30)),
    (7, 6): ((-12, 0), (12, 0), (24, -18), (24, -42), (12, -60), (-12, -60), (-48, -30)),
}


def _tail(z, k, d, linear, period):
    """6*k*H(z) plus V(z % k), for z >= 0. This offset cancels in differences."""
    m, t = divmod(z, d)
    u, v = period[t % k]
    return ((2*z + 4*t + linear)*m + d + u)*m + v


def solve(n, a, b, d, expr, total):
    """Add ordinary performances once, then charge only extra festival shows."""
    if not n:
        return 0
    _, opening, score = expr
    closing = opening[7]
    ordinary = closing if type(closing) is int else closing[7]
    late = -score[7][5]

    # Day 3 is the earliest possible festival day. Days 0..2 are all late.
    if n <= 3:
        z = b - late*d
        penalty = (z//d)**2
        if n > 1:
            penalty += ((z+a)//d)**2
        if n > 2:
            penalty += ((z+2*a)//d)**2
        return ordinary * penalty

    k = -a
    g = gcd(k, d)
    if g > 1:
        # The discarded part of b cannot affect any floor.
        k, b, d = k//g, b//g, d//g
    period = _PERIOD[k, d % k]
    linear = 3*(k+1-d)

    # Late errors have numerator p-k*x. The opening dates are at least
    # 33 days before alignment, hence always outside the late margin.
    p = b - late*d
    steps = k*n
    z = p - steps
    left = _tail(p, k, d, linear, period)
    right = _tail(z, k, d, linear, period) if z >= d else period[p % k][1]
    value = ordinary * (left-right)

    centre = -opening[4]//2
    radius = isqrt(centre*centre - opening[5])
    start = centre - radius
    if n > start:
        stop = centre + radius + 1
        left = _tail(p-k*start, k, d, linear, period)
        if n > stop:
            right = _tail(p-k*stop, k, d, linear, period)
        value += (opening[6]-ordinary) * (left-right)

    # Use -floor(t/d) = floor((d-1-t)/d) and read from day n-1 back
    # to day zero. Negative indices have zero early penalty. The closing
    # dates start at least 33 days after alignment, beyond the early margin.
    q = (1-score[5])*d - b - k - 1
    z = q + steps
    if z >= d:
        right = _tail(z, k, d, linear, period)
        value += ordinary * (right-period[q % k][1])
        if type(closing) is tuple:
            centre = -closing[4]//2
            radius = isqrt(centre*centre - closing[5])
            start = centre - radius
            if n > start:
                stop = centre + radius + 1
                left = _tail(q+k*start, k, d, linear, period)
                if n > stop:
                    right = _tail(q+k*stop, k, d, linear, period)
                value += (closing[6]-ordinary) * (right-left)
    return value // (6*k)
