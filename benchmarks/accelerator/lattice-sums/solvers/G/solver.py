"""Compare two integer floor lines by disjoint strips and phase shifts."""
from math import gcd


def _translate(c, x):
    """P(x+i,y) in the original monomial order."""
    s, p, q, u, v, w, f, g, h, j = c
    return (s+x*(p+x*(u+x*f)), p+x*(2*u+3*f*x), q+x*(v+x*g),
            u+3*f*x, v+2*g*x, w+x*h, f, g, h, j)


def _value(c, x, y):
    s, p, q, u, v, w, f, g, h, j = c
    return s+x*(p+x*(u+x*f))+y*(q+x*(v+x*g)+y*(w+x*h+y*j))


def _progression(c, x, y, a, b, n):
    """Sum P(x+i*a,y+i*b) about the midpoint. Odd powers cancel."""
    s, p, q, u, v, w, f, g, h, j = c
    x, y = 2*x+(n-1)*a, 2*y+(n-1)*b
    # Eight times the midpoint value and twice the quadratic coefficient.
    # The average squared displacement of the indices is (n²-1)/12.
    mid = 8*s+x*(4*p+x*(2*u+x*f))+y*(4*q+x*(2*v+x*g)+y*(2*w+x*h+y*j))
    curve = (a*a*(2*u+3*f*x+g*y)+2*a*b*(v+g*x+h*y)+b*b*(2*w+h*x+3*j*y))
    return n*(3*mid+(n*n-1)*curve)//24


def _band(start, stop, a, b, d, p, q, r, tie, other, sign, cubic, fourth):
    """Here z is y or y-sign. Both costs use the first column y."""
    n = stop-start
    if n <= 8:
        ans = 0
        for x in range(start, stop):
            y = (a*x+b)//d
            ans += _value(tie if y == (p*x+q)//r else other, x, y)
        return ans
    if start:
        # Translate x once so the strip needs no prefix subtraction.
        tie, other = _translate(tie, start), _translate(other, start)
        b, q = b+a*start, q+p*start
    shift = 0
    if a != p or d != r:
        # Project V onto the reduced left grid. If floor(d*V)-a*x
        # agrees at both ends, monotonicity makes it constant throughout.
        g = gcd(a, d)
        a, b, d = a//g, b//g, d//g
        u = q*d//r
        if u == (q*d + (p*d-a*r)*(n-1))//r:
            p, q, r = a, u, d
            if q == b or abs(q-b) == d:
                return cubic(n, a, b, d, tie if q == b else other)
    if a == p and d == r:
        # The lines have a common reduced period. Move z one unit
        # towards y to exchange matches and mismatches when advantageous.
        gap = abs(q-b)
        if gap+gap > d:
            tie, other = other, tie
            q += sign*d
            sign = -sign
            gap = d-gap
        if gap <= 4:
            inv = pow(a, -1, d)
            # The exceptional residues are [0,gap) or [d-gap,d).
            # Each gives one progression of pairs (x+i*d, y+i*a).
            ans = cubic(n, a, b, d, tie) if any(tie) else 0
            x = ((0 if sign > 0 else -gap) - b)*inv % d
            delta = tuple(v-u for u,v in zip(tie, other))
            for _ in range(gap):
                if x < n:
                    y = (a*x+b)//d
                    count = (n-1-x)//d+1
                    if count == 1:
                        ans += _value(delta, x, y)
                    else:
                        ans += _progression(delta, x, y, d, a, count)
                x = (x+inv) % d
            return ans
        # z(x) = y(x+shift) + lift. Allow any integer part of the slope.
        aim = (q-b) % d
        for span in (1, 2, 3):
            residue = (a*span) % d
            if aim == residue or aim == d-residue:
                shift = span if aim == residue else -span
                lift = (q-b-a*shift)//d
                break

    # G(t) - G(t-sign) = 12*(tie-other)(x,t). Therefore 12 times
    # the charge is 12*tie(x,y) + G(z) - G(y), even at ties.
    s, X, Y, xx, xy, yy, xxx, xxy, xyy, yyy = (u-v for u,v in zip(tie,other))
    # A..F multiply y, xy, y², x²y, xy², y³. Gij multiplies x^i y^j.
    A = sign*(12*s+2*yy)+6*Y
    B = sign*(12*X+2*xyy)+6*xy
    C = sign*(6*Y+3*yyy)+6*yy
    D, E, F = 12*sign*xx+6*xxy, 6*sign*xy+6*xyy, 4*sign*yy+6*yyy
    G31, G22, G13, G04 = 12*sign*xxx, 6*sign*xxy, 4*sign*xyy, 3*sign*yyy
    if shift:
        # G(x+h,y+lift)-G(x,y) is only cubic. Sum it on the
        # original domain and correct the two short end caps.
        h = -shift
        u, v, w = h*(B+h*(D+h*G31)), h*(2*D+3*h*G31), h*(E+h*G22)
        if lift:
            z = lift
            c, e, f = C+w, E+2*h*G22, F+h*G13
            delta = (z*(A+u+z*(c+z*(f+z*G04))), z*(B+v+z*(e+z*G13)),
                     u+z*(2*c+z*(3*f+4*z*G04)), z*(D+3*h*G31+z*G22),
                     v+z*(2*e+3*z*G13), w+z*(3*f+6*z*G04), z*G31,
                     3*h*G31+2*z*G22, 2*h*G22+3*z*G13, h*G13+4*z*G04)
        else:
            delta = (0, 0, u, 0, v, w, 0, 3*h*G31, 2*h*G22, h*G13)
        cost = tuple(12*u+v for u,v in zip(tie,delta))
        ans = cubic(n, a, b, d, cost) if any(cost) else 0
        first, factor = (0, -1) if shift > 0 else (shift, 1)
        for base in (first, n+first):
            for x in range(base, base+abs(shift)):
                t, i = (a*x+b)//d + lift, x-shift
                ans += factor*t*(A+i*(B+i*(D+i*G31))
                                 + t*(C+i*(E+i*G22)+t*(F+i*G13+t*G04)))
            factor = -factor
        return ans//12

    zc = (0, 0, A, 0, B, C, 0, D, E, F)
    yc = tuple(12*u-v for u,v in zip(tie,zc))
    if G31 or G22 or G13 or G04:
        return (fourth(n, p, q, r, zc+(0,G31,G22,G13,G04), cubic)
                + fourth(n, a, b, d, yc+(0,-G31,-G22,-G13,-G04), cubic))//12
    return (cubic(n, p, q, r, zc) + cubic(n, a, b, d, yc))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Split at the unrounded crossings of -1, 0 and +1, then sum locally."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    tie = yes if rel in ('<=', '==', '>=') else no
    low = yes if rel in ('>', '>=', '!=') else no
    high = yes if rel in ('<', '<=', '!=') else no
    if n == 1:
        y, z = b//d, q//r
        c = tie if y == z else low if z < y else high
        return c[0]+y*(c[2]+y*(c[5]+y*c[9]))
    if yes == no:
        return cubic(n, a, b, d, yes)
    if n <= 8:
        ans = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            ans += _value(tie if y == z else low if z < y else high, x, y)
        return ans
    # D = slope*x + offset is dr times the unrounded gap V-U.
    # Negative D permits low or tie, positive D permits high or tie.
    slope, offset, unit = p*d-a*r, q*d-b*r, d*r
    if not slope:
        other = low if offset < 0 else high
        if not offset or other is tie or abs(offset) >= unit:
            c = tie if not offset else other
            return cubic(n, a, b, d, c) if any(c) else 0
        # Floor division composes, including for negative intercepts.
        # Both reduced denominators equal d/gcd(a,d).
        g = gcd(a, d)
        a, b, d = a//g, b//g, d//g
        q //= r//d
        if b == q or abs(q-b) == d:
            return cubic(n, a, b, d, tie if b == q else other)
        return _band(0, n, a, b, d, a, q, d, tie, other, 1 if b > q else -1,
                     cubic, fourth)

    # Orient the gap to increase. The split m includes exact zero
    # on the right, where the test in the strip always returns tie.
    direction = 1
    if slope < 0:
        slope, offset = -slope, -offset
        low, high = high, low
        direction = -1
    end = offset+slope*(n-1)
    if end <= -unit or (end <= 0 and low is tie):
        return cubic(n, a, b, d, low) if any(low) else 0
    if offset >= unit or (offset >= 0 and high is tie):
        return cubic(n, a, b, d, high) if any(high) else 0

    result = 0
    if a % d == 0 or p % r == 0:
        # An integral slope makes the oriented difference one rounded
        # line. Remove its constant fractional part and turn ceil into
        # floor by adding unit-1 to the numerator when needed.
        if a % d == 0:
            offset += direction*r*(b%d) + (unit-1 if direction < 0 else 0)
        else:
            offset += -direction*d*(q%r) + (unit-1 if direction > 0 else 0)
        lo = 0 if low is tie else min(n, max(0, -(offset//slope)))
        hi = n if high is tie else min(n, max(0, -((offset-unit)//slope)))
        if lo < hi and any(tie):
            result = cubic(hi-lo, a, b+a*lo, d, _translate(tie,lo) if lo else tie)
    else:
        m = 0 if offset >= 0 else n if end < 0 else -(offset//slope)
        lo = m if low is tie else max(0, (-unit-offset)//slope+1)
        hi = m if high is tie else min(n, -((offset-unit)//slope))
        if lo < m:
            result += _band(lo, m, a, b, d, p, q, r, tie, low, direction, cubic, fourth)
        if m < hi:
            result += _band(m, hi, a, b, d, p, q, r, tie, high, -direction, cubic, fourth)
    if lo and any(low):
        result += cubic(lo, a, b, d, low)
    if hi < n and any(high):
        result += cubic(n-hi, a, b+a*hi, d, _translate(high,hi) if hi else high)
    return result
