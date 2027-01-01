"""Sum cubic charges selected by comparing two rounded lines.

An affine gap stays between zero and one on a single interval, where
the floors differ by zero or one. A negative gap down to -1 reverses
the sign. Thus z is either y or y+s for a fixed direction s in {-1, 1}.
For P = yes - no, take Q with Q(x,y+s) - Q(x,y) = 12 P(x,y).
Then 12 no(x,y) - Q(x,y) and Q(x,z) together pay the chosen charge
scaled by 12. Folding the default into the first polynomial needs just
two one-line sums per mixed interval, even for equality across a crossing.
"""

from math import gcd


def _move(c, x, y=0):
    """Coefficients after moving both origins to (x,y)."""
    h, i, j, k, xy, m, u, v, w, t = c
    if x:
        h += x*(i + x*(k + x*u))
        i += x*(2*k + 3*x*u)
        j += x*(xy + x*v)
        k += 3*x*u
        xy += 2*x*v
        m += x*w
    if y:
        h += y*(j + y*(m + y*t))
        i += y*(xy + y*w)
        j += y*(2*m + 3*y*t)
        k += y*v
        xy += 2*y*w
        m += 3*y*t
    return h, i, j, k, xy, m, u, v, w, t


def _few(start, end, left, right, s, yes, no):
    a, b, d = left
    p, q, r = right
    result = 0
    for x in range(start, end):  # At most six positions.
        y = (a*x+b)//d
        z = (p*x+q)//r
        choose = (s*(z-y) > 0) if s else (y != z)
        h, i, j, k, xy, m, u, v, w, t = yes if choose else no
        result += (h + x*(i + x*(k + x*u))
                   + y*(j + x*(xy + x*v) + y*(m + x*w + y*t)))
    return result


def _strip(start, end, left, right, s, yes, no, cubic, fourth):
    size = end-start
    if size <= 6:
        return _few(start, end, left, right, s, yes, no)
    a, b, d = left
    p, q, r = right
    if start:
        # Evaluate a late interval on its own. A shared integer translation
        # leaves the comparison and the one-step gap unchanged. This avoids
        # subtracting large prefixes and removes the starting floor height.
        origin, b = divmod(a*start+b, d)
        q += p*start - origin*r
        yes = _move(yes, start, origin)
        no = _move(no, start, origin)

    h, i, j, k, xy, m, u, v, w, t = no
    # A linear change of fee only needs the first two primitives.
    if yes[3:] == no[3:]:
        A, B, C = s*(yes[0]-h), s*(yes[1]-i), yes[2]-j
        if C:
            A, B, C = 2*A-C, 2*B, s*C
            lhs = (2*h, 2*i, 2*j-A, 2*k, 2*xy-B, 2*m-C, 2*u, 2*v, 2*w, 2*t)
            rhs = (0, 0, A, 0, B, C, 0, 0, 0, 0)
            return (cubic(size, a, b, d, lhs) + cubic(size, p, q, r, rhs)) // 2
        lhs = (h, i, j-A, k, xy-B, m, u, v, w, t)
        rhs = (0, 0, A, 0, B, 0, 0, 0, 0, 0)
        return cubic(size, a, b, d, lhs) + cubic(size, p, q, r, rhs)

    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = yes
    c0, c1, c2 = c0-h, c1-i, c2-j
    c3, c4, c5 = c3-k, c4-xy, c5-m
    c6, c7, c8, c9 = c6-u, c7-v, c8-w, c9-t
    # For a fixed x the primitives of 1,y,y²,y³ with step s are
    # s*y, (s*y²-y)/2, (2s*y³-3y²+s*y)/6, (s*y⁴-2y³+s*y²)/4.
    # Their differences work at negative integers and at either tie.
    A = s*(12*c0+2*c5) - 6*c2
    B = s*(12*c1+2*c8) - 6*c4
    C = s*(6*c2+3*c9) - 6*c5
    D = 12*s*c3 - 6*c7
    E = 6*(s*c4-c8)
    F = 4*s*c5 - 6*c9
    lhs = (12*h, 12*i, 12*j-A, 12*k, 12*xy-B, 12*m-C,
           12*u, 12*v-D, 12*w-E, 12*t-F)
    rhs = (0, 0, A, 0, B, C, 0, D, E, F)
    if c6 or c7 or c8 or c9:
        g, f, e, h4 = 12*s*c6, 6*s*c7, 4*s*c8, 3*s*c9
        lhs += (0, -g, -f, -e, -h4)
        rhs += (0, g, f, e, h4)
        value = (fourth(size, a, b, d, lhs, cubic)
                 + fourth(size, p, q, r, rhs, cubic))
    else:
        value = cubic(size, a, b, d, lhs) + cubic(size, p, q, r, rhs)
    return value // 12


def _integer(n, left, A, B, D, s, both, yes, no, cubic):
    # When one floor is affine, subtract it inside the other floor.
    # Test s*floor((A*x+B)/D) for positivity or for a nonzero value.
    if s < 0:
        A, B = -A, D-1-B
    a, b, d = left
    if not A:
        active = B >= D or (both and B < 0)
        return cubic(n, a, b, d, yes if active else no)
    if A < 0:
        A, B = -A, D-1-B
        if not both:
            # Complement f>0 by testing 1-f>0, now increasing.
            B += D
            yes, no = no, yes
    # The no interval ends when the numerator reaches D. For a nonzero
    # test it starts when the numerator first reaches zero.
    lo = min(n, max(0, -(B//A))) if both else 0
    hi = min(n, max(0, (D-1-B)//A + 1))
    if lo == hi:
        return cubic(n, a, b, d, yes)
    value = cubic(lo, a, b, d, yes) if lo else 0
    value += cubic(hi-lo, a, b+a*lo, d, _move(no, lo) if lo else no)
    if hi < n:
        value += cubic(n-hi, a, b+a*hi, d, _move(yes, hi))
    return value


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    if yes == no:
        return cubic(n, a, b, d, no)
    # Normalize to a strict test or a difference in either direction.
    if rel in ("<=", ">=", "=="):
        yes, no = no, yes
    both = rel in ("==", "!=")
    s = -1 if rel in (">", "<=") else 1
    if n <= 6:
        return _few(0, n, left, right, 0 if both else s, yes, no)
    p, q, r = right
    if a == p and d == r:
        # Sharing the slope also shares the attainable residue lattice.
        # Round both intercepts down to it before testing the phase gap.
        unit = gcd(a, d)
        if unit > 1:
            a, b, q, d = a//unit, b//unit, q//unit, d//unit
            left, right = (a, b, d), (a, q, d)
        gap = s*(q-b)
        if both and gap < 0:
            gap, s = -gap, -s
        if gap <= 0 or gap >= d:
            return cubic(n, a, b, d, yes if gap >= d else no)
        return _strip(0, n, left, right, s, yes, no, cubic, fourth)
    if not a % d:
        return _integer(n, left, p-r*(a//d), q-r*(b//d), r, s, both, yes, no, cubic)
    if not p % r:
        return _integer(n, left, a-d*(p//r), b-d*(q//r), d, -s, both, yes, no, cubic)
    scale = d*r
    drift = s*(p*d-a*r)
    first = s*(q*d-b*r)
    # For != choose the orientation in which the real gap increases.
    if both and drift < 0:
        s, drift, first = -s, -drift, -first
    last = first + drift*(n-1)
    if drift >= 0:
        low = -scale if both else 0
        before, after = (yes if both else no), yes
        if first >= scale:
            return cubic(n, a, b, d, yes)
        if last <= low:
            return cubic(n, a, b, d, before)
        if not drift and not first:
            return cubic(n, a, b, d, no)
        # Include exact endpoints of the strip. The one-step identity
        # still holds there. For a constant gap neither division runs.
        start = -((first-low)//drift) if first < low else 0
        end = (scale-first)//drift + 1 if last > scale else n
    else:
        before, after = yes, no
        if first <= 0:
            return cubic(n, a, b, d, no)
        if last >= scale:
            return cubic(n, a, b, d, yes)
        start = -((first-scale)//drift) if first > scale else 0
        end = (-first)//drift + 1 if last < 0 else n

    value = 0
    if start and any(before):
        value = cubic(start, a, b, d, before)
    if end < n and any(after):
        value += cubic(n-end, a, b+a*end, d, _move(after, end))
    if start >= end:
        return value
    if both and first < 0:
        # A negative gap uses the backward primitive. Split once at
        # zero instead of subtracting two overlapping comparison totals.
        cut = -(first//drift) if last > 0 else end
        if start < cut:
            value += _strip(start, cut, left, right, -s, yes, no, cubic, fourth)
        start = cut
    if start < end:
        value += _strip(start, end, left, right, s, yes, no, cubic, fourth)
    return value
