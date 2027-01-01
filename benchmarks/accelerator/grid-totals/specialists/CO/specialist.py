"""Squared scan error on the diamond with two slanted label margins.

The generator fixes the plot center, rule order and a homogeneous
quadratic A*x² + B*x*y + C*y² in scanner coordinates. For disjoint
tip cuts, subtract their moments from the full symmetric diamond.
Other cases use arithmetic progressions of column endpoints, pairing
adjacent columns on the half-slope. Neither path uses a floor sum
callback or a loop over the image.
"""


def _tip(k, x, y, A, B, C, flat=False):
    """Return 36 times the cost removed at a tip pointing right.

    The tip pixel is (x,y). At distance j back from it the pixels are
    (x-j,y-j+i), 0 <= i <= 2j. The label test becomes 2r-j-i > p
    and removes exactly j+i <= k for k=2r-p-1. A straight image
    boundary removes j <= k. Whole columns end at 3j <= k for the
    label. Any remaining points form a second triangle.
    """
    h = k+1 if flat else k//3+1
    x, y = 6*x, 6*y

    # First triangle. The 2j+1 ordinates at each j are symmetric.
    # Summing for 0 <= j < h gives h² points with zero covariance.
    # u,v are 6h times the centroid. The other term uses the sums of
    # squared deviations from it, scaled by 36.
    u, v = h*(x-4*h+3)+1, h*y
    square = h*h
    total = u*(A*u+B*v)+C*v*v + (square-1)*(A+square*(2*A+6*C))

    # Now t=k-j runs from 0 to k-h with 0 <= i <= t. The displacements
    # from the tip are (t-k,t+i-k). Their two variances and covariance,
    # in xx,xy,yy order, are (4,6,12)*(count-1)/36 by summing powers
    # of t and i. Here u,v are six times the centroid.
    length = k-h+1
    if not length:
        return total
    count = length*(length+1)//2
    u, v = x-2*k-4*h, y-6*h
    return total + count*(u*(A*u+B*v)+C*v*v + (2*count-2)*(2*A+3*B+6*C))


def _run(n, X, T, dt, a, b, c, pair=None):
    """48 times the cost of n columns or pairs, with rows 0 <= y < t.

    X,T are twice the means of x,t. With z stepping by two from 1-n to
    n-1, a single-column run has 2*x=X+z and 2*t=T+dt*z. Summing the
    quadratic over y gives a cubic in z. Its odd terms cancel and the
    mean of z² is (n²-1)/3. Here a,b,c are 2*A,B,2*C.
    """
    ax, ct = a*X, c*(T-1)
    center = T*(3*X*(ax+b*(T-2))+ct*(T-2))
    u, v = ax+b*(T-1), b*X+ct
    if pair is None:
        bend = a*T+dt*(2*u+dt*v)
        return n*(center+(n*n-1)*bend)

    # For paired columns 2*x=X+2z+s and 2*t=T-z-pair*s, s in {-1,1}.
    # Symmetry removes all but the constant, z² and s² terms. The mean
    # of s² is one. The paired step in t is always -1.
    center += 3*(a*T+pair*(v-2*u))
    bend = 4*(a*T-u)+v
    return 2*n*(center+(n*n-1)*bend)


def solve(width, height, rules, c, cubic, fourth):
    """Sum squared displacement for the generated scanner and label geometry."""
    if not width or not height:
        return 0
    cx, cy = width//2, height//2
    A, B, C = c[3], c[4], c[5]
    r = rules[0][2]-cx+cy
    if not r:
        return cx*(A*cx+B*cy)+C*cy*cy

    # Plot coordinates u=x-cx, v=cy-y. The labels require 2u+v <= p
    # and -u+2v <= q. Both p and q are at least r and less than 2r.
    p = rules[4][2]-2*cx+cy
    q = rules[5][2]+cx+2*cy
    east, south = width-1-cx, height-1-cy

    # On a single axis the radius fits and just one label shortens it.
    if width == 1 or height == 1:
        if width == 1:
            lo, hi, weight = cy-q//2, cy+r, C
        else:
            lo, hi, weight = cx-r, cx+p//2, A
        return weight*(hi-lo+1)*(3*(hi+lo)**2+(hi-lo+1)**2-1)//12

    # A point violating both margins must have 5(u+v) >= 3p+q+4 by
    # adding the second violation to three copies of the first.
    # Since r <= 0.48*(cx+cy) < max(cx,cy), at most one axis can clip.
    #
    # At distance j back from the east tip the minimum of 2u+v is
    # 2r-3j. At the west tip the maximum of -u+2v is r+j. Likewise
    # the north minimum of -u+2v is 2r-3j and the south maximum of
    # 2u+v is 3j-r. Keep the direct formula when missing east or north
    # marks are already removed, and missing west or south marks are
    # entirely clear of both labels.
    kr, kt = 2*r-p-1, 2*r-q-1
    if (5*r < 3*p+q+4
            and (r <= east or (3*(r-east-1) <= kr and 2*r-cx-1 <= q))
            and (r <= south or (3*(r-cy-1) <= kt and 2*r-3*south-3 <= p))):
        center = cx*(A*cx+B*cy)+C*cy*cy
        s = r*(r+1)
        # The diamond has 2s+1 pixels and sum u² = sum v² = s(s+1)/3.
        total = 36*(2*s+1)*center + 12*s*(s+1)*(A+C)
        total -= _tip(kr, cx+r, cy, A, B, C)
        # Rotate scanner coordinates to (-y,x) for the top label.
        total -= _tip(kt, r-cy, cx, C, -B, A)
        if r > cx:
            total -= _tip(r-cx-1, r-cx, cy, A, -B, C, True)
        elif r > south:
            total -= _tip(r-south-1, cy+r, cx, C, B, A, True)
        return total//36

    # The bottom of the plot is v=-min(south,r-|u|). The top label
    # never falls below zero, so only the right margin can wipe out
    # whole columns. Test p-2u against both u-r and -south.
    left = -min(cx, r)
    right = min(east, (p+r)//3, (p+south)//2)
    x0 = 2*cx
    a, b, c = 2*A, B, 2*C

    # Add the prefix ending just after the lowest printed row.
    base = 2*(cy+1+r)
    if r <= south:
        total = _run(1-left, x0+left, base+left, 1, a, b, c)
        if right:
            total += _run(right, x0+1+right, base-1-right, -1, a, b, c)
    else:
        lo, hi = max(left, south-r), min(right, r-south)
        total = _run(hi-lo+1, x0+lo+hi, 2*height, 0, a, b, c)
        if left < lo:
            m = left+lo-1
            total += _run(lo-left, x0+m, base+m, 1, a, b, c)
        if hi < right:
            m = hi+right+1
            total += _run(right-hi, x0+m, base-m, -1, a, b, c)

    # Subtract the prefix before the first printed row. The top boundary
    # is min(r+u, (q+u)/2, r-u, p-2u, cy). The cap cy needs no prefix.
    # The half-slope ends at the first of its two downhill crossings.
    begin = q-2*r
    end = min((-begin)//3, (2*p-q)//5)
    hi = min(begin, cy-r-1)
    if left <= hi:
        m = left+hi
        total -= _run(hi-left+1, x0+m, 2*(cy-r)-m, -1, a, b, c)

    lo, hi = max(left, begin+1), min(right, end, 2*cy-q-1)
    if lo <= hi:
        # Within each pair the second prefix loses (q+lo) mod 2 rows.
        # The first row of the next pair always moves up by one.
        n, odd = divmod(hi-lo+1, 2)
        t = cy-((q+lo)//2)
        if odd:
            x, y = cx+hi, t-n
            total -= 4*y*(6*x*(a*x+b*(y-1))+c*(y-1)*(2*y-1))
        if n:
            drop = (q+lo) & 1
            total -= _run(n, x0+2*(lo+n)-1, 2*t-n+1-drop, -1, a, b, c, drop)

    lo, hi = max(end, r-cy)+1, min(right, p-r)
    if lo <= hi:
        m = lo+hi
        total -= _run(hi-lo+1, x0+m, 2*(cy-r)+m, 1, a, b, c)

    lo = max(end, p-r, (p-cy)//2)+1
    if lo <= right:
        m = lo+right
        total -= _run(right-lo+1, x0+m, 2*(cy-p+m), 2, a, b, c)
    return total//48
