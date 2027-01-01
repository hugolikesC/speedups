"""Total the two scroll routes for the generated dashboard bookmark mask.

All twelve half-planes come in reflected, axis-swapped families. Center
the mask and take a diamond minus four disjoint corners. Only one rounded
edge needs summation, even when the original two dimensions differ.
"""


def _cost(x, y, c):
    # Both mixed cubics have coefficient one. There are no pure cubics.
    return (c[0] + x * (c[1] + c[3] * x)
            + y * (c[2] + c[5] * y + x * (c[4] + x + y)))


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    # Recover the bookmark and the radius d of the diagonal diamond.
    top = rules[8][2]
    cx = (top - rules[10][2]) // 2
    cy = (top - rules[9][2]) // 2
    d = top - cx - cy
    center = _cost(cx, cy, c)
    if not d:
        return center

    # At centered offsets (i,j), sign reflections cancel all odd powers.
    # Swapping axes then gives mean cost center + k*(i*i+j*j)/2.
    # The diamond has 1+2*T points, with sum of i*i equal to T*(T+1)/3.
    k = c[3] + c[5] + cx + cy
    T = d * (d + 1)
    total = (1 + 2 * T) * center + k * (T * (T + 1) // 3)

    # The distance to each border is at least floor(.46*(N-1)), where
    # N=min(width,height). With b/a < .30 each axis extent is < .439*N,
    # enough for N>=22. Below 22 the extent is the integer radius r,
    # at most floor(.42*N). Only N=3,5 can clip, only on the negative
    # sides, by one cell. Then d=r<=2 and the mask is the full diamond
    # except for the offending axis tips.
    if d <= 2:
        if cx < d:
            total -= _cost(cx - d, cy, c)
        if cy < d:
            total -= _cost(cx, cy - d, c)
        return total

    a, b, upper = rules[0]
    reach = upper - a * cx - b * cy
    # In i>=j>=0 the strongest remaining constraint is a*i+b*j<=reach.
    # Since (a+b)*d <= 2*reach, a removed point has i>j. At fixed j
    # the missing i run from t+1 to d-j, t=floor((reach-b*j)/a).
    gap = a * d - reach
    if gap <= 0:
        return total
    n = (gap - 1) // (a - b) + 1

    # Q(j,z) sums twelve times the mean cost over i=1..z.
    # Q(j,z) = z*(A + 6*k*j*j + k*z*(3+2*z)).
    # Sum Q(j,d-j)-Q(j,t) over j=0..n-1 with one cubic call.
    A = 12 * center + k
    cap = d * (A + k * d * (3 + 2 * d))
    tip = reach // a
    axis = cap - tip * (A + k * tip * (3 + 2 * tip))
    if n > 1:
        weights = (cap, -A - 6 * k * T, -A, k * (3 + 12 * d),
                   0, -3 * k, -8 * k, -6 * k, 0, -2 * k)
        cut = cubic(n, -b, reach, a, weights)
        # Four images for j=0 and eight for j>0, each scaled by twelve.
        return total - (2 * cut - axis) // 3
    return total - axis // 3
