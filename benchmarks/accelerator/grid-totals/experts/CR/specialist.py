"""Sum duration-weighted squared imbalance for the media export model.

Use the signed gap in seconds t = x - y as the inner coordinate. The two
queue limits become constants. All other edges rise with x, in an order
fixed by heavy/light near 3 and title/camera near 5/8. The score becomes
(2*x - t) * (setup + extra*t)**2, linear in the outer coordinate.

Only the four stage edges and the storage edge can require a floor sum.
Each is used at most once. No loop here scales with either clip length.
"""


def _chain(width, lines):
    """Keep first integer columns of the envelope in order of dominance."""
    chain = []
    for m, b, d in lines:
        # Increasing slopes for a maximum, decreasing for a minimum.
        # Either way the next line wins from ceil(intersection) onwards.
        while chain:
            start, p, q, r = chain[-1]
            cut = -((b*r - q*d) // (m*r - p*d))
            if cut > start:
                break
            chain.pop()
        if not chain:
            cut = 0
        if cut < width:
            chain.append((cut, m, b, d))
    return chain


def _span(bottom, top, stop):
    """Clip to columns where the two rational edges overlap."""
    i = j = -1
    while True:
        s, m, b, d = bottom[i]
        t, p, q, r = top[j]
        # For this pair we need slope*x + offset >= 0. This constraint
        # applies everywhere, and is sufficient where both lines win.
        slope = p*d - m*r
        offset = q*d - b*r
        if slope < 0:
            limit = offset // (-slope) + 1
            if limit < stop:
                stop = limit
        elif slope:
            start = -(offset // slope)
            if start >= s and start >= t:
                return start, stop
        elif offset < 0:
            return 0, 0
        if not (s or t):
            return 0, stop
        if s >= t:
            i -= 1
        if t >= s:
            j -= 1


def solve(width, height, rules, c, cubic, fourth):
    """Sum two quartic prefixes over at most eleven active edges."""
    if not width or not height:
        return 0
    # Early booking limits come from negated inequalities, so their
    # stored right sides are the negatives of the minimum stage times.
    heavy, light, render = rules[3]
    early_render = rules[2][2]
    encode, early_encode = rules[5][2], rules[4][2]
    extra = rules[6][0]
    lead, lag = rules[6][2] // extra, rules[7][2] // extra
    title, camera, capacity = rules[8]
    a, b, d = c[1], c[3], c[6]

    # With one type of material absent, the score is z*(a +/- b*z + d*z²).
    # Clip the remaining duration directly, then sum its three powers.
    if width == 1 or height == 1:
        if width == 1:
            rate1, rate2, size, first, last = light, heavy, camera, -lead, lag
            b = -b
        else:
            rate1, rate2, size, first, last = heavy, light, title, -lag, lead
        lo = max(0, first, -rules[0][2], -(early_render // rate1),
                 -(early_encode // rate2))
        hi = min(width + height - 2, last, rules[1][2], capacity // size,
                 render // rate1, encode // rate2)
        if lo > hi:
            return 0
        u, v = hi*(hi+1)//2, lo*(lo-1)//2
        return ((u-v)*(a + (u+v)*d)
                + b*(u*(2*hi+1) - v*(2*lo-1))//3)

    # Exact 3:1 stage rates give integer render lines. Divide each
    # signed limit downwards before constructing either envelope.
    if heavy == 3*light:
        render, early_render = render // light, early_render // light
        encode, early_encode = encode // light, early_encode // light
        heavy, light = 3, 1
    both = heavy + light
    # Each tuple (m,b,d) denotes (m*x+b)/d. The slope of the storage
    # constraint lies between 1 + light/heavy and the duration slope 2.
    bottom = _chain(width, (
        (0, -lag, 1), (1, 1-height, 1), (both, -encode, heavy),
        (title+camera, -capacity, camera), (2, -rules[1][2], 1),
        (both, -render, light)))
    top = _chain(width, (
        (both, early_render, light), (2, rules[0][2], 1),
        (both, early_encode, heavy), (1, 0, 1), (0, lead, 1)))
    lo, hi = _span(bottom, top, width)
    if hi <= lo:
        return 0

    # P(x,t+1) - P(x,t) = 12 times the cost at (x,t), even for
    # negative t. P = t*(f + A*x + t*(g + B*x + t*(h + C*x + J*t))).
    A, B, C = 24*a - 12*b + 4*d, 12*(b-d), 8*d
    f, g, h, J = 6*a - 2*b, 6*(b-a) - 3*d, 6*d - 4*b, -3*d
    total = 0
    for chain, adjust in ((top, 0), (bottom, 1)):
        end = hi
        subtotal = 0
        for start, m, intercept, den in reversed(chain):
            if start >= end:
                continue
            if start < lo:
                start = lo
            n = end - start
            # Count up to floor(top)+1 and subtract up to ceil(bottom).
            # Even a thin column containing no integer gives equal ends.
            v = m*start + intercept + den - adjust
            F, G, H = f + A*start, g + B*start, h + C*start
            if n == 1:
                y = v // den
                subtotal += y*(F + y*(G + y*(H + y*J)))
            elif not m:
                # Fixed lead or lag leaves only an arithmetic series.
                base = F + v*(G + v*(H + v*J))
                step = A + v*(B + v*C)
                subtotal += n*v*(2*base + (n-1)*step)//2
            elif den == 1:
                # Substitute t=m*i+v, keeping the outer t as a factor.
                z, w = H + v*J, C + m*J
                e, k, q = G + v*z, B + m*z + v*w, m*w
                pairs = n*(n-1)//2
                squares = pairs*(2*n-1)//3
                cubes = pairs*pairs
                fourths = squares*(6*pairs-1)//5
                subtotal += ((F + v*e)*(v*n + m*pairs)
                             + (A + m*e + v*k)*(v*pairs + m*squares)
                             + (m*k + v*q)*(v*squares + m*cubes)
                             + m*q*(v*cubes + m*fourths))
            else:
                # One floor sum per active fractional edge. Translating
                # the index changes just three coefficients of P.
                subtotal += fourth(n, m, v, den,
                                   (0, 0, F, 0, A, G, 0, 0, B, H,
                                    0, 0, 0, C, J))
            end = start
            if end == lo:
                break
        total += -subtotal if adjust else subtotal
    return total // 12
