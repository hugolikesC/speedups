"""Stationery stock pulls with paired count, surplus, item and volume bands.

Use the symmetry of the forecast to cancel the odd part of the prize
polynomial. Only a crop by the stock box can require a quartic floor sum.
"""


def _tail(lo, hi, a, b, w, sign, even, odd, fourth):
    """One unpaired side of the stock window, scaled by 24."""
    A, B, C, D = even
    E, F, g, h, i, j = odd
    if sign < 0:
        E, F, g, h, i, j = -E, -F, -g, -h, -i, -j
    # Translate X = lo + z in the coefficients of 1, Y, Y² and Y³.
    p = A + lo * (E + lo * (B + lo * g))
    s = F + lo * (C + lo * h)
    v = D + lo * i
    if hi == lo+1:
        y = (w-a*lo)//b
        pair = y*(y+1)
        return 2 * ((2*y+1)*(6*p + 2*v*pair) + pair*(6*s + 3*j*pair))
    q = E + lo * (2 * B + 3 * lo * g)
    r = B + 3 * lo * g
    t = C + 2 * lo * h
    # Scale the sum over 1..T plus half the value at Y=0 by 12,
    # where T is the signed upper edge. Reflecting both coordinates negates
    # exactly the odd coefficients above and accounts for a lower edge.
    coeff = (6*p, 6*q, 12*p + 6*s + 2*v, 6*r, 12*q + 6*t + 2*i,
             6*(s+v) + 3*j, 6*g, 12*r + 6*h, 6*(t+i), 4*v + 6*j,
             0, 12*g, 6*h, 4*i, 3*j)
    return 2 * fourth(hi-lo, -a, w-a*lo, b, coeff)


def solve(width, height, rules, c, cubic, fourth):
    """Sum over the forecast polygon for the paired stationery case rules."""
    if not width or not height:
        return 0
    # Count and surplus have identical tolerances. Recover the forecast
    # from these two upper bounds and use deviations from it as coordinates.
    S = (rules[0][2] + rules[1][2]) // 2
    cy = (rules[0][2] - rules[2][2]) // 2
    cx = rules[0][2] - S - cy
    p, b = c[3], c[5]
    pens, books = p*cx + cy, cx + b*cy
    sheets = 2*cx + cy
    A = pens * books * (sheets+1)
    if not S:
        return A
    if width == 1 or height == 1:
        # With one stock fixed at zero every band gives radius S for
        # the other stock. The margin is always at least S.
        quadratic = b*(1+3*cy) if width == 1 else p*(1+6*cx)
        return (2*S+1) * (3*A + quadratic*S*(S+1)) // 3
    P, N = rules[4][2] - pens, rules[6][2] - books
    H = rules[8][2] - sheets
    k, f, volume = rules[10]
    V = volume - k*cx - f*cy

    # The two end normals (p,1) and (1,-1) bound the horizontal radius.
    # Before rounding the tolerances, their intersection satisfies every
    # other band. Each normal between them in slope order is a difference
    # of nonnegative multiples of these normals. The reverse triangle
    # inequality for the weighted Euclidean lengths gives the claim.
    # Flooring a tolerance changes no integer test. Thus inside the radius
    # the real slice before rounding is nonempty and the integer upper
    # end cannot be more than one below the integer lower end.
    rx, ry = (P+S)//(p+1), (N+S)//(b+1)
    flip = ry > min(cy, height-1-cy)
    # The longer axis always fits. For maximum index m its radius is
    # below 0.35m (or zero), and each margin is at least 0.42m - 0.5.
    # Put a cropped axis first so the upper and lower edges stay paired.
    if flip:
        left, right = min(cy, ry), min(height-1-cy, ry)
        lines = ((-1, 1, S), (1, p, P), (1, 2, H), (1, 1, S),
                 (f, k, V), (b, 1, N))
    else:
        left, right = min(cx, rx), min(width-1-cx, rx)
        lines = ((-1, 1, S), (1, b, N), (k, f, V), (1, 1, S),
                 (2, 1, H), (p, 1, P))

    # Even part around the forecast is A + B*X² + C*X*Y + D*Y².
    g, h, i, j = c[6:]
    B = p + 3*g*cx + h*cy
    C = c[4] + 2*(h*cx + i*cy)
    D = b + i*cx + 3*j*cy
    if flip:
        B, D = D, B
    if left != right:
        E = (p*books + pens)*(sheets+1) + 2*pens*books
        F = (books + b*pens)*(sheets+1) + pens*books
        odd = (F, E, j, i, h, g) if flip else (E, F, g, h, i, j)
        even = A, B, C, D
        direction = 1 if right > left else -1

    # The case volume ratio is strictly between 1/2 and 1. This fixes
    # the slope order above. The upper boundary of feasible Y is the
    # minimum of the lines on integer X before flooring.
    inner, outer = min(left, right), max(left, right)
    hull = []
    for a, d, w in lines:
        while hull:
            start, u, v, limit = hull[-1]
            cut = -((limit*d - w*v) // (a*v - u*d))
            if cut > start:
                break
            hull.pop()
        else:
            cut = -outer
        if cut <= outer:
            hull.append((cut, a, d, w))

    # At X the lower limit is -T(-X), where T is the upper boundary.
    # Split each column at zero, assigning half its central value to
    # each side. Polynomial sums extend to negative endpoints too.
    # For paired X the odd terms cancel. With K = 2*T+1, the scaled
    # contribution of the two halves at X and -X is
    # K*(24*A + 24*B*X² + 2*D*(K²-1)) + 6*C*X*(K²-1).
    total = 0
    stop = outer + 1
    for start, a, d, w in reversed(hull):
        lo, hi = start, stop
        stop = start
        if lo < -inner:
            total += _tail(lo, min(hi, -inner), a, d, w, -direction, even, odd, fourth)
            lo = -inner
        if hi > inner+1:
            total += _tail(max(start, inner+1), hi, a, d, w, direction, even, odd, fourth)
            hi = inner+1
        n = hi - lo
        if n <= 0:
            continue
        if n == 1:
            K = 2*((w-a*lo)//d) + 1
            total += 24*K*(A + B*lo*lo) + (2*D*K + 6*C*lo)*(K*K-1)
            continue
        z = lo + hi - 1
        if d == 1:
            slope = -a
            K = 2*w + 1 + slope*z
        else:
            first, last = (w-a*lo)//d, (w-a*(hi-1))//d
            slope, remainder = divmod(last-first, n-1)
            if remainder:
                # Six times the paired primitive in local coordinates.
                base = A + B*lo*lo
                coeff = (6*base, 12*B*lo, 12*base + 6*C*lo + 2*D, 6*B,
                         24*B*lo + 6*C, 6*(C*lo+D), 0, 12*B, 6*C, 4*D)
                total += 4 * cubic(n, -a, w-a*lo, d, coeff)
                continue
            # Integral endpoint slope means all intermediate floors
            # follow it, since the endpoint residuals lie in [0,1).
            K = first + last + 1
        # Center an affine segment at twice its midpoint z. Odd powers
        # vanish and the mean squared doubled offset is (n²-1)/3.
        k2 = K*K-1
        center = K*(24*A + 6*B*z*z + 2*D*k2) + 3*C*z*k2
        curve = 2*B*(K + 2*slope*z) + slope*(2*D*K*slope + C*(z*slope+2*K))
        total += n * (center + (n*n-1)*curve)
    return total // 24
