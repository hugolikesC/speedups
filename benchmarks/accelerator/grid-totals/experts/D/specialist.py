"""Integrate crop moves by displacement from the reference pan.

Let x=start+j, y=finish+j+k. A frame at time t with tolerance P
requires |j+t*k/D| <= P. Each P is an integer, the five t are ordered
and spaced D/5 apart. Thus all upper bounds on j have a common lower
envelope f(k)=min(P-t*k/D), with lower bound -f(-k).

The charge is (C+g*(2*j+k))*(1+(delta+k)**2). Reflection through the
reference pan negates j and k. Where the two reflected frame boundaries
share an interval, their degree-four prefix terms cancel, so one cubic
sum integrates both. Only an asymmetric grid cut can break this pairing.
"""


def _plain(lo, stop, a, b, delta):
    """Sum (a+b*k)*(1+(k+delta)**2) using symmetry about the midpoint."""
    n = stop-lo
    mid = lo+stop-1
    u, v = 2*a+b*mid, mid+2*delta
    return n*(3*u*(4+v*v)+(n*n-1)*(u+2*b*v))//24


def _extent(radius, x, y, frames, duration):
    # On the positive side j >= -x and j+k <= y. Compare each
    # frame with those two edges, and the edges with each other.
    limit = min(radius, x+y)
    for t, p in frames:
        limit = min(limit, (p+x)*duration//t, (p+y)*duration//(duration-t))
    return limit


def _caps(lo, stop, x, y, centre, g, delta, frames, duration):
    """Clip f(k) to min(x,y-k). The two caps can only take the ends."""
    i = j = y-x+1
    for t, p in frames:
        i = min(i, (p-x)*duration//t+1)
        j = max(j, -((p-y)*duration//(duration-t)))
    i = max(lo, min(stop, i))
    j = max(lo, min(stop, j))
    # The oriented sum over j=1..z at a given k is
    # z*(centre+g*(1+k+z))*(1+(k+delta)**2), also for negative z.
    total = 0
    if i > lo and x:
        total = _plain(lo, i, x*(centre+g*(1+x)), x*g, delta)
    if j < stop:
        m = centre+g*(1+y)
        total += _plain(j, stop, m*y, -m, delta)
    return i, j, total


def _frame(lo, stop, t, p, duration, side, centre, g, delta, cubic, fourth):
    """Integrate one frame on its active interval, moving the origin to lo."""
    n = stop-lo
    b = p*duration-t*lo
    if n == 1:
        z = b//duration
        if not side:
            return z*(2*centre*(1+delta*delta+lo*lo)+4*g*delta*lo*(1+lo+z))
        return z*(centre+side*g*(1+lo+z))*(1+(lo+side*delta)**2)
    if n <= 60:
        # Each t is an odd number of seconds plus half a frame. Where
        # the residual's integer part stays fixed, the floor identity
        # floor((m+r)/10) = (m+floor(r))//10 for integer m lets us
        # use denominator ten. The residual changes at least once
        # every 60 steps, even at 30 frames per second.
        unit = duration//10
        odd, half = divmod(t, unit)
        drift = (-half*lo)//unit
        if (-half*(stop-1))//unit == drift:
            b = 10*p-odd*lo+drift
            t, duration = odd, 10
    if not side:
        # Pair the prefixes at (g, delta) and (-g, -delta).
        # Both evaluate at the same floor z after reflection.
        cross = 4*g*delta
        square = 2*centre+cross
        linear = 2*centre*(1+delta*delta)+lo*(cross+lo*square)
        weights = (0, 0, linear, 0, cross+2*lo*square, cross*lo,
                   0, square, cross, 0)
        return cubic(n, -t, b, duration, weights)
    g *= side
    u = lo+side*delta
    a, v = 1+u*u, centre+g*(lo+1)
    weights = (0, 0, a*v, 0, 2*u*v+a*g, a*g, 0, v+2*u*g, 2*u*g, 0,
               0, g, g, 0, 0)
    return fourth(n, -t, b, duration, weights)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    if width == 1 or height == 1:
        axis = int(width == 1)
        lo, stop = 0, max(width, height)
        for i in (0, 2, 4, 6, 8):
            d = rules[i][axis]
            lo = max(lo, -(rules[i+1][2]//d))
            stop = min(stop, rules[i][2]//d+1)
        return _plain(lo, stop, c[0], c[1], 0) if stop > lo else 0

    duration = rules[0][0]+rules[0][1]
    # Each positive and negative pair encodes centre +/- spare.
    first_centre = (rules[0][2]-rules[1][2])//2
    last_centre = (rules[8][2]-rules[9][2])//2
    delta = (last_centre-first_centre)//(rules[8][1]-rules[0][1])
    start = (first_centre-rules[0][1]*delta)//duration
    finish = start+delta
    X, Y = width-1-start, height-1-finish
    g = c[1]
    centre = c[0]+g*(start+finish)
    frames = tuple((rules[i][1], (rules[i][2]+rules[i+1][2])//(2*duration))
                   for i in (0, 2, 4, 6, 8))
    # A real column exists exactly when each upper bound reaches every
    # lower bound. For frames i,j this requires |k|*|i-j| <= 5*(Pi+Pj).
    # If the real interval misses the lattice its two prefixes cancel.
    a, b, d, e, f = (row[1] for row in frames)
    radius = min(5*(a+f)//4, 5*min(a+e, b+f)//3,
                 5*min(a+d, b+e, d+f)//2, 5*min(a+b, b+d, d+e, e+f))
    max_x = a+frames[0][0]*radius//duration
    max_y = f+(duration-frames[-1][0])*radius//duration
    if min(X, start) >= max_x and min(Y, finish) >= max_y:
        # Even the outermost frame bounds fit in the grid.
        parts = [(-radius, radius+1, 0)]
        total = _plain(-radius, radius+1, centre, g, delta)
    else:
        pos = _extent(radius, start, Y, frames, duration)
        neg = _extent(radius, X, finish, frames, duration)
        # Count the term at j=0 once. The two oriented prefixes add
        # the rest, or subtract it back if zero is outside the column.
        total = _plain(-neg, pos+1, centre, g, delta)
        l1, r1, plus = _caps(-neg, pos+1, X, Y, centre, g, delta, frames, duration)
        l2, r2, minus = _caps(-pos, neg+1, start, finish, centre, -g, -delta,
                              frames, duration)
        total += plus+minus
        # Split at the ends of the two remaining frame intervals.
        # An overlap uses side zero and shares a single cubic call.
        cuts = sorted((l1, r1, l2, r2))
        parts = []
        for lo, stop in zip(cuts, cuts[1:]):
            u, v = l1 <= lo < r1, l2 <= lo < r2
            if lo < stop and (u or v):
                parts.append((lo, stop, u-v))
        if not parts:
            return total

    # Slopes are already decreasing. A new frame wins from the first
    # integer at its crossing, removing any fully covered earlier edge.
    chain = []
    first, last = parts[0][0], parts[-1][1]
    for i, (t, p) in enumerate(frames):
        while chain:
            lo, j, _, q = chain[-1]
            cut = -(5*(q-p)//(i-j))
            if cut > lo:
                break
            chain.pop()
        else:
            cut = first
        if cut < last:
            chain.append((cut, i, t, p))
    chain.append((last, 0, 0, 0))
    idx = 0
    for lo, stop, side in parts:
        while lo < stop:
            while chain[idx+1][0] <= lo:
                idx += 1
            end = min(stop, chain[idx+1][0])
            _, _, t, p = chain[idx]
            total += _frame(lo, end, t, p, duration, side, centre, g, delta, cubic, fourth)
            lo = end
    return total
