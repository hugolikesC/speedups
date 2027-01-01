"""Total proofing time for the two-count stamp and ink assortment.

Use the generator's four rules in order. Pack time per pad exceeds fit
time per stamp. Each ratio is at least two. A feasible kit has x,y >= 1.
Work along the ink count y because the cost is linear in x. All but one
edge can then be summed using ordinary powers. The budget edge takes at
most one cubic floor sum, independent of how other edges split the rows.
"""


def _moments(lo, hi):
    """Sums of y, y² and y³ over the inclusive interval."""
    left, right = lo*(lo-1), hi*(hi+1)
    s = (right-left)//2
    squares = (right*(2*hi+1)-left*(2*lo-1))//6
    return s, squares, s*(left+right)//2


def _excluded(n, q, u, v, w, a, b, j, k, m):
    """Six times the cost at 1 <= y <= n, 1 <= x < y/q.

    Reverse the sum. For each x from 1 to floor(n/q) subtract the
    prefix through q*x from that through n. The last row at y=q*x
    is allowed by the ratio and therefore absent from this correction.
    """
    count = n//q
    pairs = count*(count+1)//2
    squares = pairs*(2*count+1)//3
    return (count*n*(u+n*(v+n*w)) + pairs*(n*(a+n*b)-j-pairs*m)
            - squares*k)


def solve(width, height, rules, c, cubic, fourth):
    """Sum setup, labels, swatches and ordered overlays for feasible kits."""
    if width < 2 or height < 2:
        return 0
    variety, stamps, colors, assembly = rules
    minimum = -variety[2]
    p, q = -stamps[1], -colors[0]
    fit, pack, budget = assembly
    stock = width-1

    # Real bounds on x at fixed y are max(minimum-y, y/q) and
    # min(p*y, stock, (budget-pack*y)/fit). Pair each lower bound
    # with each upper bound to find the exact projection onto integer y.
    lo = max((minimum+p)//(p+1), minimum-stock)
    hi = min(height-1, q*stock, (budget-fit*minimum)//(pack-fit),
             q*budget//(fit+q*pack))
    if hi < lo:
        return 0

    # F(y,t) = 6 * sum of the kit cost from x=1 through t
    #        = t * (A+B*y+C*y² + (D+E*y)*t).
    # Subtract F at the last excluded x from F at the upper floor.
    # On the real projection these arguments can coincide (no integer
    # between the bounds) but cannot be in the wrong order.
    setup, stamp, pad, _, swatch, overlay, _, _, _, _ = c
    D, E = 3*stamp, 3*swatch
    A, B, C = 6*setup+D, 6*pad+E, 6*overlay
    # For at most five rows, factor F(y,top)-F(y,before) directly.
    if hi-lo < 5:
        total = 0
        for y in range(lo, hi+1):
            top = min(p*y, stock, (budget-pack*y)//fit)
            before = max(minimum-1-y, (y-1)//q)
            total += (top-before)*(A+y*(B+y*C)+(D+y*E)*(top+before))
        return total//6

    # The upper edge rises, may flatten at stock, then falls.
    first = lo
    end = min(hi, stock//p, budget//(fit*p+pack))
    total = 0
    if first <= end:
        s, t, z = _moments(first, end)
        total = p*(A*s+(B+p*D)*t+(C+p*E)*z)
        first = end+1
    if first <= hi:
        end = min(hi, (budget-fit*stock)//pack)
        if first <= end:
            s, t, _ = _moments(first, end)
            total += stock*((A+stock*D)*(end-first+1)+(B+stock*E)*s+C*t)
            first = end+1
    if 0 <= hi-first < 4:
        # A short final edge fits in four direct prefix evaluations.
        for y in range(first, hi+1):
            t = (budget-pack*y)//fit
            total += t*(A+y*(B+y*C)+(D+y*E)*t)
    elif first <= hi:
        # Traverse backwards from hi. In F(hi-i,t) the floor t is
        # (pack*i + budget - pack*hi) // fit, with a positive slope.
        weights = (0, 0, A+hi*(B+hi*C), 0, -B-2*hi*C, D+hi*E,
                   0, C, -E, 0)
        total += cubic(hi-first+1, pack, budget-pack*hi, fit, weights)

    # The last excluded x starts at minimum-1-y while minimum-y >= y/q.
    end = min(hi, q*minimum//(q+1))
    if lo <= end:
        r = minimum-1
        s, t, z = _moments(lo, end)
        total -= ((A+D*r)*(r*(end-lo+1)-s) + (B-D+E*r)*(r*s-t)
                  + (C-E)*(r*t-z))
        lo = end+1

    if lo <= hi and hi > q:
        # Beyond the switch, the excluded prefix through n ink colors
        # has 1 <= x < y/q. At fixed x the prefix over 1..n costs
        # n*(u+n*(v+n*w)+x*(a+n*b)) in the same scale. At n=q*x
        # this becomes j*x+k*x²+m*x³, with no floor left to sum.
        u, v, w = 6*setup+3*pad+overlay, 3*(pad+overlay), 2*overlay
        a, b = 2*D+E, E
        j, k, m = q*u, q*(a+q*v), q*q*(b+q*w)
        total -= _excluded(hi, q, u, v, w, a, b, j, k, m)
        if lo > q+1:
            total += _excluded(lo-1, q, u, v, w, a, b, j, k, m)
    return total//6
