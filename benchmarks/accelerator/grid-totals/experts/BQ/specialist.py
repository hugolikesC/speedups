"""Exact sundae ticket totals from symmetry about the target recipe.

The first four gauges bound a common octagon. The other two each cut
one pair of opposite corners. Pair opposite recipes before summing to
cancel every term of odd total degree in the offsets. All the straight
sides then have closed forms. Only the sweetness cut can need a single
cubic floor sum, even though the original score contains cubic terms.
"""


def _box(w, h, k, p, q, r):
    """Sum k + 6*(p*u² + q*u*v + r*v²) on [1,w] by [1,h]."""
    return (w*h*(k + p*(w+1)*(2*w+1) + r*(h+1)*(2*h+1))
            + 6*q*(w*(w+1)//2)*(h*(h+1)//2))


def _tip(n, reach, rem, k, p, q, r):
    """The final n columns under 4*u+v <= 4*reach+rem, starting at v=1."""
    if not n:
        return 0
    # Work inward from the tip so u = reach-i and height H = rem+4*i.
    # The column is H times a quadratic in i obtained by expanding
    # k + 6*p*u² + (H+1)*(3*q*u + r*(2*H+1)).
    b = 3*q*reach + r*(2*rem+1)
    s = 8*r - 3*q
    a0 = k + 6*p*reach*reach + (rem+1)*b
    a1 = 4*b + (rem+1)*s - 12*p*reach
    a2 = 6*p + 4*s
    one = n*(n-1)//2
    two = one*(2*n-1)//3
    return (a0*(rem*n + 4*one) + a1*(rem*one + 4*two)
            + a2*(rem*two + 4*one*one))


def solve(width, height, rules, c, cubic, fourth):
    """Use the game's six paired gauge readings and its swirl coefficients."""
    if not width or not height:
        return 0
    # Aroma and reversed tartness have coefficients (4,1) and (-4,1).
    # Both have the same half width M as the two cocoa gauges.
    aroma = rules[0][2]
    M = (aroma + rules[1][2])//2
    x = (aroma - rules[2][2])//8
    y = aroma - M - 4*x
    reach, rem = divmod(M, 4)
    dish, red, dark, _, mix, _, _, berry, cocoa, _ = c
    center = dish + red*x + dark*y + x*y*(mix + berry*x + cocoa*y)
    if reach == 0:
        return center
    if reach == 1:
        # The radius-one octagon has just four neighbors. The target
        # may lie on a boundary when a slider has three positions.
        for a, b in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if 0 <= a < width and 0 <= b < height:
                center += dish + red*a + dark*b + a*b*(mix + berry*a + cocoa*b)
        return center

    # Neither slider clips the octagon now. For n >= 8 the reach is at
    # most floor(.38*n*sqrt(17)/4) <= floor(.45*(n-1)). With n = 6 or 7
    # it is at most 2. Smaller sliders cannot have reached this branch.
    # The paired score at offsets (u,v),(-u,-v) is twice the even part
    # center + p*u² + q*u*v + r*v². Accumulate three times the result.
    p, r = berry*y, cocoa*x
    q = mix + 2*(berry*x + cocoa*y)
    k = 6*center
    together = p+r
    total = 3*center*(4*reach+1) + together*reach*(reach+1)*(2*reach+1)

    # The axes are counted. Take positive magnitudes u,v in each quadrant.
    # The common bounds are 4*u+v <= M and u+4*v <= M. Both diagonal
    # gauges allow the axis endpoints, so only tint cuts opposite signs
    # and only sweetness cuts equal signs. For ticket radius R, each
    # diagonal meets u=v at most .71*R from either axis (the two gauge
    # weights differ by at most 1/16 of a cocoa unit). The octagon corner
    # is at u=v=M/5 >= .8*R, so the diagonal separates the two tips.

    # Opposite signs give u+v <= tint. Beyond m in either direction the
    # straight tip alone applies. Add both tips at once by transposition.
    tint = rules[8][2] + x-y
    m = (M-tint)//3
    total += _tip(reach-m, reach, rem, 2*k, together, -2*q, together)
    total += _box(m, m, k, p, -q, r)
    n = 2*m-tint
    if n > 0:
        # Remove the triangle i=m-u, j=m-v with i+j<n. Its means of
        # i, i² and i*j are (n-1)/3, n*(n-1)/6 and (n-1)*(n-2)/12.
        common = 6*m*m - 4*m*(n-1)
        total -= (n*(n+1)//2)*(k + together*(common + n*(n-1))
                               - q*(common + (n-1)*(n-2)//2))

    # Equal signs give f*u+d*v <= sweet. Intersect this with each tip.
    # Inside [1,a] by [1,b] the diagonal implies both octagon bounds.
    f, d, top = rules[10]
    sweet = top - f*x - d*y
    a = (d*M-sweet)//(4*d-f)
    b = (f*M-sweet)//(4*f-d)
    total += _tip(reach-a, reach, rem, k, p, q, r)
    total += _tip(reach-b, reach, rem, k, r, q, p)
    full = min(a, (sweet-d*b)//f)
    total += _box(full, b, k, p, q, r)
    if full < a:
        # Remaining columns have H=floor((sweet-f*u)/d). Translate
        # u=start+i in the same cubic column formula used by _tip.
        start = full+1
        weights = (0, 0, k+r+start*(6*p*start+3*q),
                   0, 12*p*start+3*q, 3*(r+q*start),
                   0, 6*p, 3*q, 2*r)
        total += cubic(a-full, -f, sweet-f*start, d, weights)
    return total//3
