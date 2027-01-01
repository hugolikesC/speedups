"""Exact totals for the twelve camera guides, in generator order.

Write r for the guide radius. Opposing slopes bound each displacement
by r*length/a <= 25r/24. For a shorter dimension of at least three this
is at most 5/12 of either dimension. The center lies between the rounded
46% and 54% positions, so no integer point needs clipping in that case.
"""


def _symmetric(width, height, rules, w, h, hold, cubic, verify=False):
    # Below 100 tiles on either axis, r < 40. All insets are zero.
    # Recover the integral center and the Manhattan radius D.
    top = rules[8][2]
    cx = (top - rules[10][2]) // 2
    cy = (top - rules[11][2]) // 2
    D = top - cx - cy
    a, b, right = rules[0]
    R = right - a*cx - b*cy
    if verify:
        # Larger jobs can also have matching insets. Check the entire
        # shape before using symmetry, including an integral center.
        for u, v, bound in rules:
            if bound - u*cx - v*cy != (D if abs(v) == 1 else R):
                return None
        if 2*R < (a+b)*D:
            return None
    W, H, T = w + cx, h + cy, hold + cx + cy
    K, S = W * H * T, W + H

    # On the full diamond |i| + |j| <= D, reflections cancel all
    # odd powers in either displacement. Each axis has second moment
    # m*(m+1)/3. For r=1 only the four neighbors can need clipping.
    m = D * (D + 1)
    total = (2*m + 1)*K + S*m*(m+1)//3
    if D == 1:
        if not cx:
            total -= (W-1)*H*(T-1)
        if cx + 1 == width:
            total -= (W+1)*H*(T+1)
        if not cy:
            total -= W*(H-1)*(T-1)
        if cy + 1 == height:
            total -= W*(H+1)*(T+1)
        return total

    # In 0 <= i <= j, just b*i + a*j <= R can trim the diamond.
    # Its boundary stays above i through D/2 by Cauchy-Schwarz
    # for zero inset, or by the explicit check above for unequal cuts.
    if a*D <= R:
        return total
    n = (a*D - R + a-b-1) // (a-b)

    # Removed points have j = floor((R-b*i)/a)+1 .. D-i. Summing
    # over both signs and both orders gives 4*(2K + S*(i*i+j*j)).
    # P(i,t) below sums 6*(2K + S*(i*i+j*j)) for j=1..t.
    A = 12*K + S
    edge = cubic(n, -b, R, a, (0, 0, A, 0, 0, 3*S, 0, 6*S, 0, 2*S))
    # Expand P(i,D-i) and sum its four powers of i.
    p = n*(n-1)//2
    d0 = D*(A + S*D*(3 + 2*D))
    diamond = (n*d0 - (A + 6*S*m)*p
               + S*p*((1 + 4*D)*(2*n-1) - 8*p))
    # On i=0 there are only four images, so undo half the cut.
    z = R // a
    return total + (2*(edge-diamond) + d0 - z*(A + S*z*(3 + 2*z)))//3


def _tilt(start, stop, slope, intercept, divisor, w, shift, fourth):
    # Set k=x-start, z=h+y. Six times the cost summed through z
    # from 1 is (w+x)*z*(z+1)*(3*(shift+x)+2*z+1), shift=hold-h.
    # Translate the x origin to evaluate the entire edge in one call.
    X = w + start
    A = 3*(shift + start) + 1
    B = A + 3*X
    return fourth(stop-start, slope, slope*start + intercept, divisor,
                  (0, 0, X*A, 0, B, X*(A+2), 0, 3, B+2, 2*X,
                   0, 0, 3, 2, 0))


def _diagonal(start, stop, slope, intercept, w, shift):
    # For slope +/-1 the primitive is a product of two quadratics
    # in k. Sum it directly with the first four power sums.
    n = stop - start
    X = w + start
    z = slope*start + intercept
    A = 3*(shift + start) + 2*z + 1
    B = 3 + 2*slope
    C, D = z*(z+1), slope*(2*z+1)
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    p = t*t
    return (X*A*(C*n + D*t + s)
            + (A + X*B)*(C*t + D*s + p)
            + B*(C*s + D*p + s*(6*t-1)//5))


def _chain(first, stop, a, b, w, h, shift, sign, L, M, N, P, Q, R, fourth):
    # Each chain bounds sign*y above. From left to right its slopes
    # are a/b, 1, b/a, -b/a, -1, -a/b. Assign ties to the earlier
    # guide. Breaks are the first integer AFTER each real intersection.
    d = a-b
    x1 = (b*M - L)//d + 1
    x2 = (N - a*M)//d + 1
    x3 = (P - N)//(2*b) + 1
    x4 = (a*Q - P)//d + 1
    x5 = (R - b*Q)//d + 1

    # For the lower chain use ceil(low)-1 = floor((numerator-1)/den).
    # Shift y by h in both chains. The lower primitive is subtracted.
    offset = (sign-1)//2
    ha, hb = h*a + offset, h*b + offset
    return (_tilt(first, x1, sign*a, sign*L+hb, b, w, shift, fourth)
            + _diagonal(x1, x2, sign, sign*M+h+offset, w, shift)
            + _tilt(x2, x3, sign*b, sign*N+ha, a, w, shift, fourth)
            + _tilt(x3, x4, -sign*b, sign*P+ha, a, w, shift, fourth)
            + _diagonal(x4, x5, -sign, sign*Q+h+offset, w, shift)
            + _tilt(x5, stop, -sign*a, sign*R+hb, b, w, shift, fourth))


def solve(width, height, rules, c, cubic, fourth):
    size = min(width, height)
    if not size:
        return 0
    # The preview cost is (w+x)*(h+y)*(hold+x+y).
    w, h = c[5], c[3]
    hold = c[4] - w - h
    if size < 100:
        return _symmetric(width, height, rules, w, h, hold, cubic)

    # Here r >= 34. Each guide lies at a distance in [0.975r-0.71,r]
    # from the center. Distinct unit normals have dot product <= 0.91.
    # Thus each guide's closest point to the center is strictly inside
    # every other guide. All edges occur in slope order, with no sorting
    # or intersection tests needed beyond the neighboring pairs.
    a, b, U = rules[0]
    V, X, Y = rules[1][2], rules[2][2], rules[3][2]
    if U+V == X+Y == rules[4][2]+rules[5][2]:
        answer = _symmetric(width, height, rules, w, h, hold, cubic, True)
        if answer is not None:
            return answer
    first = -((V+X)//(2*a))
    stop = (U+Y)//(2*a) + 1
    # Inside this real projection the rounded bounds can leave a column
    # empty, in which case its two primitives agree automatically.
    upper = _chain(first, stop, a, b, w, h, hold-h, 1, X, rules[10][2],
                   rules[6][2], rules[4][2], rules[8][2], U, fourth)
    lower = _chain(first, stop, a, b, w, h, hold-h, -1, V, rules[9][2],
                   rules[5][2], rules[7][2], rules[11][2], Y, fourth)
    return (upper - lower)//6
