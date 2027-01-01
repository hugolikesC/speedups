"""Sum a cubic on grid slices -B(x) <= y <= U(x).

Both envelopes are minima of lines. Jump from a minimum to its first
loss, charging it once even if the opposite edge changes mid-run.
For m constraints this takes O(m²) comparisons, O(m) space and at
most one floor sum per active sloping line.
"""


def _moments(lo, hi):
    """Sums of 1, x, x² and x³ on the inclusive interval."""
    n, s = hi-lo+1, hi+lo
    linear, spread = n*s//2, n*n-1
    return n, linear, n*(3*s*s+spread)//12, linear*(s*s+spread)//4


def _active(lines, start, stop):
    """Find a minimum at start and the last x where it remains one."""
    if len(lines) == 1:
        return lines[0] + (stop,)
    if len(lines) == 2:
        # Put the steeper line first. It can only lose to the other.
        (a, b, d), (p, q, r) = lines
        slope, gap = a*r-p*d, q*d-b*r
        if slope < 0:
            a, b, d, p, q, r = p, q, r, a, b, d
            slope, gap = -slope, -gap
        if slope*start >= gap:
            return p, q, r, stop
        if slope*stop <= gap:
            return a, b, d, stop
        lines[:] = [(p, q, r)]
        return a, b, d, gap//slope

    candidates = iter(lines)
    a, b, d = next(candidates)
    val = a*start+b
    for p, q, r in candidates:
        other = p*start+q
        diff = other*d-val*r
        if diff < 0 or (not diff and p*d < a*r):
            a, b, d, val = p, q, r, other

    # A rival that fails to win at stop loses on the whole interval.
    # Each surviving rival has strictly lower slope. Ties at its crossing
    # belong to the current edge. Compact the survivors in the same list.
    last, end, keep = stop, a*stop+b, 0
    for line in lines:
        p, q, r = line
        if (p*stop+q)*d < end*r:
            lines[keep] = line
            keep += 1
            last = min(last, (q*d-b*r)//(a*r-p*d))
    del lines[keep:]
    return a, b, d, last


def _segment(lo, hi, a, b, d, c):
    """A forced equality d*y=a*x+b leaves at most one progression."""
    if d != 1:
        from math import gcd
        g = gcd(a, d)
        if b % g:
            return 0
        a, b, d = a//g, b//g, d//g
        if d != 1:
            lo += (-(a*lo+b)*pow(a, -1, d)) % d
            if lo > hi:
                return 0
    n = (hi-lo)//d+1
    # Write each point as ((X+d*t)/2, (Y+a*t)/2) for t running in
    # steps of two from 1-n to n-1. Odd powers vanish, mean t²=(n²-1)/3.
    X, Y = 2*lo+(n-1)*d, 2*((a*lo+b)//d)+(n-1)*a
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    mid = (8*s+4*(x*X+y*Y) + X*X*(2*xx+xxx*X+xxy*Y)
           + 2*xy*X*Y + Y*Y*(2*yy+xyy*X+yyy*Y))
    quad = (d*d*(2*xx+3*xxx*X+xxy*Y) + 2*d*a*(xy+xxy*X+xyy*Y)
            + a*a*(2*yy+3*yyy*Y+xyy*X))
    return n*(3*mid+(n*n-1)*quad)//24


def _part(first, last, a, b, d, weights, fourth):
    """Integrate one complete run of the exclusive prefix in y."""
    if first > last:
        return 0
    n = last-first+1
    b += a*first
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    if d == 1 and not (B or E or C or F or H or D or G or I or J):
        return A*n*(2*b+(n-1)*a)//2
    if not a or n == 1:
        t = b//d
        _, x, xx, xxx = _moments(first, last)
        return t*(n*(A+t*(E+t*(H+t*J))) + x*(B+t*(F+t*I)) + xx*(C+t*G) + xxx*D)

    # Shift to x=first+j for a single call. Pure j powers stay zero.
    if first:
        A += first*(B+first*(C+first*D))
        B += first*(2*C+3*first*D)
        C += 3*first*D
        E += first*(F+first*G)
        F += 2*first*G
        H += first*I
    if d == 1 or a % d == 0:
        # The prefix endpoint itself is affine. Combine the powers of
        # j weighted by t before substituting t=a*j+b into W/t.
        a, b = a//d, b//d
        u = n*(n-1)//2
        v, w = u*(2*n-1)//3, u*u
        m0, m1, m2 = b*n+a*u, b*u+a*v, b*v+a*w
        m3 = b*w+a*(v*(6*u-1)//5)
        h, i = H+J*b, I+J*a
        e, f, g = E+b*h, F+a*h+b*i, G+a*i
        return ((A+b*e)*m0 + (B+a*e+b*f)*m1 + (C+a*f+b*g)*m2 + (D+a*g)*m3)
    if first:
        weights = 0, 0, A, 0, B, E, 0, C, F, H, 0, D, G, I, J
    return fourth(n, a, b, d, weights)


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi, bottom, top = 0, width-1, 0, height-1
    preference = 0
    for u, v, w in rules:
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//-u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = max(bottom, -(w//-v))
        else:
            preference += (v % u == 0) - (u % v == 0)
    if hi < lo or top < bottom:
        return 0

    # Prefer the orientation with more integer slopes, avoiding floor sums.
    if preference > 0:
        lo, hi, bottom, top = bottom, top, lo, hi
        c = c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]
    # Clip x at the easier y endpoint and reject rules slack at the harder one.
    upper, lower = [], []
    for u, v, w in rules:
        if not u or not v:
            continue
        if preference > 0:
            u, v = v, u
        if v > 0:
            easy, hard, lines = w-v*bottom, w-v*top, upper
        else:
            easy, hard, lines = w-v*top, w-v*bottom, lower
        if u > 0:
            if u*hi <= hard:
                continue
            hi = min(hi, easy//u)
        else:
            if u*lo <= hard:
                continue
            lo = max(lo, -(easy//-u))
        if lo > hi:
            return 0
        if top != bottom:
            lines.append((-u, w, abs(v)))

    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if not upper and not lower:
        m, i, ii, iii = _moments(lo, hi)
        n, j, jj, jjj = _moments(bottom, top)
        return (n*(s*m+x*i+xx*ii+xxx*iii) + j*(m*y+i*xy+ii*xxy)
                + jj*(m*yy+i*xyy) + jjj*m*yyy)

    upper.append((0, top, 1))
    lower.append((0, -bottom, 1))
    a, b, d, end_u = _active(upper, lo, hi)
    p, q, r, end_b = _active(lower, lo, hi)
    # A failed pair excludes every x up to its own crossing. Jump to
    # the crossing, even when that skips entire runs of other lines.
    while True:
        slope, offset = a*r+p*d, b*r+q*d
        if slope*lo+offset >= 0:
            break
        if slope*hi+offset < 0:
            return 0
        lo = -(offset//slope)  # The signs at lo and hi imply slope > 0.
        if lo > end_u:
            a, b, d, end_u = _active(upper, lo, hi)
        if lo > end_b:
            p, q, r, end_b = _active(lower, lo, hi)

    if not slope and not offset:
        # This pair forces equality everywhere. Any strict challenger
        # makes the slice empty from its first win onward.
        return _segment(lo, min(end_u, end_b), a, b, d, c)

    # W(x,t) = 12 times the sum on [0,t). The valid column contributes
    # W(x,floor(U)+1) - W(x,-floor(B)). When U+B >= 0 a column with
    # no integer y has equal endpoints, including a fractional point.
    # For B=(p*x+q)/r the lower index is floor((-p*x+r-1-q)/r).
    weights = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
               0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy, 0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    start_u = start_b = lo
    total = 0
    while True:
        # Every pair is feasible at lo. Only a falling pair can now
        # close the slice, and it can never reopen after that failure.
        if slope < 0:
            hi = min(hi, offset//-slope)
        end = min(end_u, end_b, hi)
        if end == end_u or end == hi:
            total += _part(start_u, end, a, b+d, d, weights, fourth)
            start_u = end+1
        if end == end_b or end == hi:
            if p or q:
                total -= _part(start_b, end, -p, r-q-1, r, weights, fourth)
            start_b = end+1
        if end == hi:
            return total//12
        if end == end_u:
            a, b, d, end_u = _active(upper, start_u, hi)
        if end == end_b:
            p, q, r, end_b = _active(lower, start_b, hi)
        slope, offset = a*r+p*d, b*r+q*d
