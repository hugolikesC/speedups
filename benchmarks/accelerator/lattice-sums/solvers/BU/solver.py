"""Compare two floors by summing disjoint intervals in local coordinates.

E charges a tie, O the other outcome. For each sign where the outcome
can differ from E there is at most one strip with |V-U| < 1. Inside,
y=floor(U) and z=floor(V) coincide or differ by one. Use the polynomial
H with H(t)-H(t-1) = 12*(E-O)(t), suppressing x. Thus 12 times the fee is

    V < U    12*E + H(z) - H(y)     = 12*O + H(z) - H(y-1)
    V >= U   12*O + H(y) - H(z-1)   = 12*E + H(y-1) - H(z-1).

These identities hold for negative floors too. Compute H once, then
translate H/t once per strip for both lines. Fold the fee into the left
polynomial or shift its line by one if that eliminates the fee. Each
strip takes at most two sums regardless of its start, length or joint period.
"""


def _move(c, k):
    """Coefficients at x = k + i. The same translation works for H/t."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s+k*(x+k*(xx+k*xxx)), x+k*(2*xx+3*k*xxx), y+k*(xy+k*xxy),
            xx+3*k*xxx, xy+2*k*xxy, yy+k*xyy, xxx, xxy, xyy, yyy)


def _plain(lo, hi, line, c, cubic):
    if hi <= lo or not any(c):
        return 0
    a, b, d = line
    if lo:
        return cubic(hi-lo, a, b+a*lo, d, _move(c, lo))
    return cubic(hi, a, b, d, c)


def _tiny(lo, hi, left, right, neg, pos, e, o):
    a, b, d = left
    p, q, r = right
    ans = 0
    for x in range(lo, hi):
        y, z = (a*x+b)//d, (p*x+q)//r
        c = o if (neg and z < y) or (pos and z > y) else e
        if c is None:
            continue
        ans += (c[0] + x*(c[1]+x*(c[3]+x*c[6]))
                + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))
    return ans


def _strip(lo, hi, positive, left, right, h, e, o, cubic, fourth):
    if hi-lo <= 4:
        return _tiny(lo, hi, left, right, True, True, e, o)
    a, b, d = left
    p, q, r = right
    if lo:
        b += a*lo
        q += p*lo
        h = _move(h, lo)
    if positive:
        q -= r
        factor, base, other = 12, o, e
    else:
        factor, base, other = -12, e, o

    # Insert the missing x-only coefficients of H. Small degrees avoid
    # the fourth-degree callback entirely.
    f = (0, 0, h[0], 0, h[1], h[2], 0, h[3], h[4], h[5])
    g = f
    if base is not None:
        if other is None:
            b -= d
        else:
            if lo:
                base = _move(base, lo)
            g = tuple(v + factor*w for v, w in zip(f, base))
    n = hi-lo
    if h[6] or h[7] or h[8] or h[9]:
        top = (0, h[6], h[7], h[8], h[9])
        f4 = f + top
        g4 = f4 if g is f else g + top
        diff = fourth(n, a, b, d, g4, cubic) - fourth(n, p, q, r, f4, cubic)
    else:
        diff = cubic(n, a, b, d, g) - cubic(n, p, q, r, f)
    return diff // factor


def _changes(n, left, e, o, cubic, a, b, d, gap, forward):
    # Parallel floors one residual step apart. Write y = u*x + sign*T(x),
    # z = u*x + sign*T(x+1) or u*x + sign*T(x-1). T increases by 0 or 1.
    step = gap if forward else -gap
    u = (a-step)//d
    sign = 1
    if step < 0:
        sign, step, b = -1, -step, d-1-b
    if not forward:
        b -= step
    # T starts at floor(b/d) in the earlier position. A jump to j
    # takes place on x=floor((j*d-b-1)/step) in original coordinates.
    j = b//d + 1
    count = (b+n*step)//d - j + 1
    result = _plain(0, n, left, e, cubic)
    if not count:
        return result
    # At a jump y = u*x + sign*(j-forward). Substitute this affine
    # form and exchange the roles of the jump index and the position.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = (v-w for v,w in zip(o,e))
    c = (s, sign*y, x+u*y, yy, sign*(xy+2*u*yy), xx+u*(xy+u*yy),
         sign*yyy, xyy+3*u*yyy, sign*(xxy+u*(2*xyy+3*u*yyy)),
         xxx+u*(xxy+u*(xyy+u*yyy)))
    if j != forward:
        c = _move(c, j-forward)
    return result + cubic(count, d, j*d-b-1, step, c)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    e, o = (yes, no) if rel in ("<=", ">=", "==") else (no, yes)
    neg = rel not in ("<", ">=")  # z < y can change the fee
    pos = rel not in (">", "<=")  # z > y can change the fee
    if e == o or left == right:
        return _plain(0, n, left, e, cubic)
    if n <= 8:
        return _tiny(0, n, left, right, neg, pos, e, o)

    a, b, d = left
    p, q, r = right
    # D = V-U in units of 1/scale. With one affine integer floor the
    # entire tie set is one interval 0 <= A*x+B < scale, with no strips.
    affine = True
    if a % d == 0:
        A, B, scale = p-(a//d)*r, q-(b//d)*r, r
    elif p % r == 0:
        A, B, scale = (p//r)*d-a, (q//r)*d-b+d-1, d
    else:
        affine = False
        if d == r:
            A, B, scale = p-a, q-b, d
        else:
            A, B, scale = p*d-a*r, q*d-b*r, d*r

    # Orient the gap in increasing order. Sign reversal exchanges the
    # two sides. For an affine floor reflect [0,scale) onto itself.
    flip = A < 0
    low, high = (pos, neg) if flip else (neg, pos)
    if flip:
        A, B = -A, (scale-1-B if affine else -B)
    end = B + A*(n-1)
    if affine:
        if not A:
            use_o = (B < 0 and low) or (B >= scale and high)
            return _plain(0, n, left, o if use_o else e, cubic)
        start = min(n, max(0, -(B//A))) if low else 0
        stop = min(n, max(0, -((B-scale)//A))) if high else n
        if start == stop:
            return _plain(0, n, left, o, cubic)
        return (_plain(0, start, left, o, cubic) + _plain(start, stop, left, e, cubic)
                + _plain(stop, n, left, o, cubic))

    if (end <= 0 and not low) or (B >= 0 and not high) or B == end == 0:
        return _plain(0, n, left, e, cubic)
    if end <= -scale or B >= scale:
        return _plain(0, n, left, o, cubic)

    if not A:
        slope, offset = (a, b) if d == r else (a*r, b*r)
        forward = (slope-B) % scale == 0
        if forward or (slope+B) % scale == 0:
            return _changes(n, left, e, o, cubic, slope, offset, scale, B, forward)

    # [start,middle) and [middle,stop) are the active negative and positive strips.
    # An exact tie at zero is safe in either strip.
    middle = 0 if B >= 0 else n if end < 0 else -(B//A)
    start = (0 if B > -scale else (-scale-B)//A+1) if low else middle
    stop = (n if end < scale else -((B-scale)//A)) if high else middle
    if low and high and start == stop:
        return _plain(0, n, left, o, cubic)

    if stop-start <= 8:
        if low and high and start and stop < n:
            delta = tuple(u-v for u, v in zip(e, o))
            return (_plain(0, n, left, o, cubic)
                    + _tiny(start, stop, left, right, neg, pos, delta, None))
        return (_plain(0, start, left, o if low else e, cubic)
                + _tiny(start, stop, left, right, neg, pos, e, o)
                + _plain(stop, n, left, o if high else e, cubic))

    delta = tuple(u-v for u, v in zip(e, o))
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = delta
    primitive = (12*s+6*y+2*yy, 12*x+6*xy+2*xyy, 6*y+6*yy+3*yyy,
                 12*xx+6*xxy, 6*xy+6*xyy, 4*yy+6*yyy,
                 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    if low and high and (start or stop < n):
        # Pay common exterior fee O once. For the remaining tie-only
        # correction the shifted form on the negative side needs no fold.
        result = _plain(0, n, left, o, cubic)
        e, o = delta, None
    else:
        result = _plain(0, start, left, o if low else e, cubic) if start else 0
        if stop < n:
            result += _plain(stop, n, left, o if high else e, cubic)
        e = e if any(e) else None
        o = o if any(o) else None
    if start < middle:
        result += _strip(start, middle, flip, left, right, primitive, e, o, cubic, fourth)
    if middle < stop:
        result += _strip(middle, stop, not flip, left, right, primitive, e, o, cubic, fourth)
    return result
