"""Symmetry reduction for the six pairs of audio cue tolerances.

Use the shorter grid axis for columns and center both axes at the proposed
edits. Each pair now has the form |u*x+v*y| <= tolerance. Only one upper
envelope is needed, since the lower edge at x is minus the upper at -x.

The long axis never clips. If its extent is M, both slacks are <= .34*M.
For either sign of x*y there is a near cue with |u/v| <= .30 and
|u*x+v*y| >= |v*y| (a far cue after swapping). Thus |y| <= .356*M.
Integer offsets this small fit on both sides of the rounded 46% to 54%
target. Only the shorter axis can leave an asymmetric piece.

On the centered part, reflection cancels all odd total degrees. A single
cubic floor sum per upper edge then accounts for both boundaries. Only
the unpaired ends, if present, need a fourth-degree primitive.
"""


def _outline(rules, swap, limit):
    # The near, middle and far ratios occupy disjoint ranges. Visit the
    # six upper lines in descending slope order, including after a swap.
    order = (0, 2, 4, 10, 8, 6) if swap else (4, 2, 0, 6, 8, 10)
    hull = []
    for i in order:
        u, v, w = rules[i]
        b = (w + rules[i+1][2]) // 2
        if swap:
            a, d = (v, -u) if u < 0 else (-v, u)
        else:
            a, d = -u, v
        # The new (a*x+b)/d becomes minimal at the first integer x
        # with delta*x >= offset. Remove pieces it replaces entirely.
        while hull:
            start, p, q, r = hull[-1]
            delta = p*d - a*r
            offset = b*r - q*d
            if offset <= delta*start:
                hull.pop()
                continue
            if offset <= delta*limit:
                hull.append(((offset-1)//delta+1, a, b, d))
            break
        else:
            hull.append((-limit, a, b, d))

    # U(x)+U(-x) >= 0 is the real projection. When the current pair
    # fails this test its exact crossing tightens the radius. All pairs
    # hold at zero. A further failure must involve a different piece.
    i = 0
    while True:
        while i+1 < len(hull) and hull[i+1][0] <= -limit:
            i += 1
        while hull[-1][0] > limit:
            hull.pop()
        _, a, b, d = hull[i]
        _, p, q, r = hull[-1]
        slope = a*r - p*d
        intercept = b*r + q*d
        if slope*limit <= intercept:
            return hull, i, limit
        limit = intercept // slope


def _end(n, k, a, b, d, upper, cx, cy, cost, fourth):
    # Work in the original nonnegative frame counts on the unpaired
    # side. The two calls add a prefix through the last included frame
    # and subtract one ending just before the first included frame.
    b += a*k
    if upper:
        x, sign = cx+k, 1
        b += (cy+1)*d
    else:
        x, sign = cx-k, -1
        a, b = -a, (cy+1)*d-1-b
    # 12 times the sum over 0 <= y < t. First form coefficients of
    # t, t², t³, t⁴ as polynomials in the physical column index.
    xx, xy, yy, xxx, xxy, xyy, yyy = cost
    A, B, C, D = 2*yy, 2*xyy-6*xy, 12*xx-6*xxy, 12*xxx
    E, F, G = 3*yyy-6*yy, 6*(xy-xyy), 6*xxy
    H, I, J = 4*yy-6*yyy, 4*xyy, 3*yyy
    if n == 1:
        t = b//d
        return sign*t*(A+x*(B+x*(C+x*D)) + t*(E+x*(F+x*G)+t*(H+x*I+t*J)))
    # Substitute x + sign*i for that index.
    weights = (0, 0, A+x*(B+x*(C+x*D)), 0, sign*(B+x*(2*C+3*x*D)),
               E+x*(F+x*G), 0, C+3*x*D, sign*(F+2*x*G), H+x*I,
               0, sign*D, G, sign*I, J)
    return sign*fourth(n, a, b, d, weights)


def _thin(width, swap, rules, cx, cy, cost, A, F):
    # At most three columns imply zero short-axis slack. Then every
    # centered upper line has the same intercept s, the long-axis
    # slack. Only the two steepest lines can bind away from zero.
    i = 0 if swap else 4
    u, v, w = rules[i]
    a, d = (v, -u) if swap else (-u, v)
    s = (w + rules[i+1][2]) // (2*d)
    total = (2*s+1)*(3*A + F*s*(s+1))//3
    if width == 1:
        return total
    # At x=1 the lower and upper offsets round inward independently.
    lo = (a+d-1)//d - s
    u, v, _ = rules[i+6]
    a, d = (v, u) if swap else (u, v)
    hi = s - (a+d-1)//d
    if lo > hi:
        return total
    xx, xy, yy, xxx, xxy, xyy, yyy = cost
    # At x=-1 the offset range is [-hi,-lo]. Sum the physical cubic
    # in y for at most two side columns, using its first three moments.
    # With three columns the rounded target is always the middle one.
    sides = (0, 2) if width == 3 else (1-cx,)
    for x in sides:
        l, r = (cy+lo, cy+hi) if x > cx else (cy-hi, cy-lo)
        p, q = l*(l-1)//2, r*(r+1)//2
        s2 = (q*(2*r+1)-p*(2*l-1))//3
        total += ((r-l+1)*x*x*(xx+x*xxx) + (q-p)*(x*(xy+x*xxy)+(q+p)*yyy)
                  + s2*(yy+x*xyy))
    return total


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    # Both near cues use the same halfway mark. Subtract their exact
    # midpoints to recover the proposed stretches without a search.
    u, v, w = rules[0]
    gap = (w-rules[1][2]) // 2
    other = (rules[6][2]-rules[7][2]) // 2
    cx = (other-gap) // (rules[6][0]-u)
    cy = (gap-u*cx) // v
    swap = width > height
    if swap:
        cx, cy = cy, cx
        width = height
        cost = c[5], c[4], c[3], c[9], c[8], c[7], c[6]
    else:
        cost = c[3:]

    # Keep the constant and quadratic terms after translation.
    xx, xy, yy, xxx, xxy, xyy, yyy = cost
    A = (cx*cx*(xx+xxx*cx+xxy*cy) + cx*cy*xy
         + cy*cy*(yy+xyy*cx+yyy*cy))
    F = yy + xyy*cx + 3*yyy*cy
    if width <= 3:
        return _thin(width, swap, rules, cx, cy, cost, A, F)
    D = xx + 3*xxx*cx + xxy*cy
    E = xy + 2*(xxy*cx + xyy*cy)

    left, right = cx, width-1-cx
    hull, first, radius = _outline(rules, swap, max(left, right))
    core = min(left, right, radius)
    # The sum of A + D*x² + E*x*y + F*y² between -U(-x) and U(x),
    # summed over symmetric columns, is the sum for t = floor(U(x)) of
    # (2t+1)*(A+D*x²) + E*x*t*(t+1) + F*t*(t+1)*(2t+1)/3.
    # If the real interval has no integer the two prefixes cancel.
    # Start with three times the terms independent of t.
    total = (2*core+1)*(3*A+D*core*(core+1))
    a0, a1, a2, b0, c0 = 6*A+F, 3*E, 6*D, 3*F, 2*F
    extra = 0
    k = -radius
    for i in range(first, len(hull)):
        _, a, b, d = hull[i]
        end = hull[i+1][0] if i+1 < len(hull) else radius+1
        if k < -core:
            stop = min(end, -core)
            extra += _end(stop-k, k, a, b, d, left > right, cx, cy, cost, fourth)
            k = stop
        if k < end and k <= core:
            stop = min(end, core+1)
            coef = a0 + k*(a1+k*a2)
            mid = b0 + a1*k
            offset = a*k + b
            if stop-k <= 2:
                t = offset//d
                total += t*(coef+t*(mid+t*c0))
                if stop-k == 2:
                    t = (offset+a)//d
                    coef += a1+(2*k+1)*a2
                    total += t*(coef+t*(mid+a1+t*c0))
            else:
                weights = (0, 0, coef, 0, a1+2*k*a2, mid, 0, a2, a1, c0)
                total += cubic(stop-k, a, offset, d, weights)
            k = stop
        if k < end:
            extra += _end(end-k, k, a, b, d, right > left, cx, cy, cost, fourth)
            k = end
    return total//3 + extra//12
