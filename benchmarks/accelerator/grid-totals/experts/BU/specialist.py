"""Count the engraving samples using symmetry about the oval's centre.

After an optional transpose, X,Y are offsets along the shorter and
longer sides of the grid. The paired normals reduce to

    4|X| + |Y| <= a,   |X| + 4|Y| <= b,
    |X-Y| <= e,        |pX+qY| <= f.

For the centred part of the grid, each point has its negative. The odd
terms in the cubic cancel. This leaves a quadratic to sum, with a cubic
primitive. Only one bevel can require a nonintegral floor sum.
"""


def _line(l, r, t, s, k, u, v, g):
    """Sum k+6uX²+6vY²+2gXY over l<X<=r and 1<=Y<=t-sX."""
    # For height h the column weighs h times
    # k+6uX²+v(h+1)(2h+1)+gX(h+1). Substitute h=t-sX in the latter
    # factor, then use the first three moments weighted by h.
    lo = l*(l+1)//2
    hi = r*(r+1)//2
    x = hi-lo
    xx = (hi*(2*r+1)-lo*(2*l+1))//3
    xxx = x*(hi+lo)
    return ((k+v*(t+1)*(2*t+1)) * (t*(r-l)-s*x)
            + (g*(t+1)-s*v*(4*t+3)) * (t*x-s*xx)
            + (6*u+s*(2*s*v-g)) * (t*xx-s*xxx))


def _shallow(r, b, k, u, v, g):
    """Sum through X=r under X+4Y<=b by exchanging the axes."""
    # The first h rows fill all r columns. Above that rectangle
    # the last column is b-4Y, an integer even before rounding.
    h = (b-r)//4
    m = b//4
    size = r*h
    total = size*(k+u*(r+1)*(2*r+1)+v*(h+1)*(2*h+1))
    if g:
        total += g*size*(r+1)*(h+1)//2
    if m > h:
        total += _line(h, m, b, 4, k, v, u, g)
    return total


def _quadrants(n, a, b, e, p, q, f, k, u, v, g, cubic):
    # For X>0 the height on each side is the least of (b-X)/4,
    # a-4X and one middle line. Use (f-pX)/q above and e-X below.
    # The other side of each bevel is redundant because at X=0
    # both bevels admit floor(b/4), and those other bounds increase.
    # The three slopes decrease in that order. Clip both switches
    # to their outside lines' intersection in case the middle is idle.
    elbow = min(n, max(0, (4*a-b)//15))
    left = max(0, min(elbow, (4*e-b)//3))
    right = min(n, max(elbow, (a-e)//3))

    # The adjustable height plus X is floor((f+(q-p)X)/q).
    # If it stays at e, both quadrants have identical integer heights
    # even if their real crossings differ. Only the endpoints matter.
    drift = q-p
    residual = f-q*e
    if 0 <= residual+drift < q and 0 <= residual+n*drift < q:
        total = _shallow(left, b, k, u, v, 0) if left else 0
        if left < right:
            total += _line(left, right, e, 1, k, u, v, 0)
        if right < n:
            total += _line(right, n, a, 4, k, u, v, 0)
        return 2*total

    l = max(0, min(elbow, (4*f-q*b)//(4*p-q)))
    r = min(n, max(elbow, (q*a-f)//(4*q-p)))
    # Combine matching portions first. The cross term cancels there.
    if l == left:
        total = 2*_shallow(l, b, k, u, v, 0) if l else 0
    else:
        total = _shallow(l, b, k, u, v, g) if l else 0
        if left:
            total += _shallow(left, b, k, u, v, -g)
    if r == right:
        if r < n:
            total += 2*_line(r, n, a, 4, k, u, v, 0)
    else:
        if r < n:
            total += _line(r, n, a, 4, k, u, v, g)
        if right < n:
            total += _line(right, n, a, 4, k, u, v, -g)

    if l < r:
        # The same test on the active interval can still eliminate
        # the floor sum when its adjusted height is constant locally.
        start = l+1
        t = (f+drift*start)//q
        if (f+drift*r)//q == t:
            if l == left and r == right and t == e:
                return total + 2*_line(l, r, t, 1, k, u, v, 0)
            total += _line(l, r, t, 1, k, u, v, g)
        else:
            # Substitute X=start+i into the column sum from _line.
            weights = (0, 0, k+v+start*(6*u*start+g), 0, 12*u*start+g,
                       3*v+g*start, 0, 6*u, g, 2*v)
            total += cubic(r-l, -p, f-p*start, q, weights)
    if left < right:
        total += _line(left, right, e, 1, k, u, v, -g)
    return total


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    a = (rules[0][2]+rules[1][2])//2
    b = (rules[2][2]+rules[3][2])//2
    e = (rules[8][2]+rules[9][2])//2
    p, q, hi = rules[10]
    f = (hi+rules[11][2])//2
    base, row, col = c[0], c[3], c[5]
    if width > height:
        width, height = height, width
        a, b = b, a
        row, col = col, row
        p, q = q, p

    # The longer side never clips. Its radius b/4 is at most
    # 0.41*sqrt(17)/4 times height-1. The shorter side may clip.
    # The two bevels have slopes of magnitude near 1, between 1/4
    # and 4. By the ellipse projection formula they admit both axis
    # intercepts floor(a/4), floor(b/4) even after integer rounding.
    cx, cy = (width-1)//2, (height-1)//2
    n, m = min(cx, a//4), b//4
    shade = base+row*cx+col*cy
    centre = (cx+1)*(cy+1)*shade
    u, v = (cy+1)*row, (cx+1)*col
    cross = shade+(cx+1)*row+(cy+1)*col

    # Triple the two axis sums including the centre exactly once.
    # The two right quadrants represent both halves by reflection,
    # so their even part is scaled by six instead of three.
    total = 3*centre*(1+2*n+2*m) + u*n*(n+1)*(2*n+1) + v*m*(m+1)*(2*m+1)
    if n:
        total += _quadrants(n, a, b, e, p, q, f, 6*centre, u, v, 3*cross, cubic)

    # When width is even, one column at the positive end can lack
    # a reflected partner. Sum the original quadratic in absolute y.
    if width % 2 == 0 and 4*(cx+1) <= a:
        x = cx+1
        cap = min(a-4*x, (b-x)//4)
        start = cy-min(cap, e-x)
        stop = cy+min(cap, (f-p*x)//q)+1
        constant = 3*(base+row*(width-1))
        extra = (stop*(stop+1)*(constant+2*col*(stop-1))
                 - start*(start+1)*(constant+2*col*(start-1)))
        return (2*total+width*extra)//6
    return total//3
