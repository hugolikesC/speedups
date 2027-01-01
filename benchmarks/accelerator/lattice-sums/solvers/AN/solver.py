"""Paired floor sums using sparse residue classes and cubic progressions.

For equal slopes each comparison repeats over the reduced left period.
Only the smaller set of exceptional residues needs a correction. With
unequal slopes the same classes can be clipped to their active ranges.
If too many residues might contribute, integrate the charge difference
once and use two single-line sums on each ambiguous interval.

There are at most two ambiguous intervals. Each needs at most six
progressions or two callbacks, independent of the joint period.
"""

from math import gcd


def _few(i, j, a, b, d, p, q, r, hi, lo, equal):
    """For up to four points, compare the right numerator with r*y."""
    result = 0
    for x in range(i, j):
        y = (a*x+b)//d
        c = hi
        if lo is not None:
            gap = p*x+q-r*y
            if gap < 0 or (equal and gap >= r):
                c = lo
        result += (c[0]+x*(c[1]+x*(c[3]+x*c[6]))
                   + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))
    return result


def _diff(hi, lo):
    return (hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2], hi[3]-lo[3], hi[4]-lo[4],
            hi[5]-lo[5], hi[6]-lo[6], hi[7]-lo[7], hi[8]-lo[8], hi[9]-lo[9])


def _straight(n, a, b, d):
    # Remove the nearest integer slope. If both residual endpoints are
    # in [0,d), every residual is, so the floor is affine on this job.
    step, drift = divmod(a, d)
    if 2*drift > d:
        step, drift = step+1, drift-d
    if 0 <= b % d + drift*(n-1) < d:
        return step, b//d, 1
    return a, b, d


def _move(c, h):
    """Coefficients of P(x+h, y), for starting an interval at zero."""
    s, x, y, xx, xy, yy, u, v, w, t = c
    return (s+h*(x+h*(xx+h*u)), x+h*(2*xx+3*h*u), y+h*(xy+h*v),
            xx+3*h*u, xy+2*h*v, yy+h*w, u, v, w, t)


def _rare(n, a, b, d, A, B, r, low, high, special, usual, cubic):
    """Correct at most six residues where A*x + B + r*residue >= 0."""
    answer = cubic(n, a, b, d, usual) if any(usual) else 0
    if low == high:
        return answer
    # After reducing the left line, every residue has exactly one
    # starting index modulo d. Invert the step to locate that index.
    inv = pow(a, -1, d)
    s, x, y, xx, xy, yy, u, v, w, t = _diff(special, usual)

    # Each class advances by (d,a). About its doubled midpoint (X,Y)
    # the doubled coordinates are (X+d*k, Y+a*k), k=1-m,3-m,...,m-1.
    # In 8*P the k² coefficient is C+D*X+E*Y. The odd powers sum to
    # zero and sum(k²) = m*(m²-1)/3. Keep a scale of 24 throughout.
    dd, da, aa = d*d, d*a, a*a
    C = 2*(xx*dd + xy*da + yy*aa)
    D = 3*u*dd + 2*v*da + w*aa
    E = v*dd + 2*w*da + 3*t*aa
    s, x, y, xx, xy, yy = 8*s, 4*x, 4*y, 2*xx, 2*xy, 2*yy
    correction = 0
    for residue in range(low, high):
        first = (residue-b)*inv % d
        m = (n-1-first)//d + 1
        if A:
            # On this progression the deciding expression changes by A*d.
            initial = A*first + B + r*residue
            if A > 0 and initial < 0:
                skip = -(initial//(A*d))
                first += d*skip
                m -= skip
            elif A < 0:
                m = min(m, initial//(-A*d) + 1)
        if m <= 0:
            continue
        X = 2*first + (m-1)*d
        Y = (a*X + 2*(b-residue))//d
        middle = (s + X*(x + X*(xx+u*X))
                  + Y*(y + X*(xy+v*X) + Y*(yy+w*X+t*Y)))
        correction += m*(3*middle + (m*m-1)*(C+D*X+E*Y))
    return answer + correction//24


def _strip(n, a, b, d, p, q, r, hi, lo, A, B, cubic, fourth):
    """Here z is either y (hi) or y-1 (lo)."""
    # For u=(a*x+b)%d, z=y iff A*x+B+r*u >= 0. The smallest and
    # largest thresholds for u occur at endpoints, even with drift.
    first = -(B//r)
    last = -((B+A*(n-1))//r) if A else first
    if first > last:
        first, last = last, first
    if last <= 6 and last <= d-first:
        # Reverse the strict inequality exactly on integers.
        return _rare(n, a, b, d, -A, -B-1, -r, 0, last, lo, hi, cubic)
    if d-first <= 6:
        return _rare(n, a, b, d, A, B, r, first, d, hi, lo, cubic)

    # Build F(x,y)-F(x,y-1) = 12*(hi-lo)(x,y) by sums of powers.
    # The charge times 12 is F(x,z) - [F(x,y)-12*hi(x,y)]. Folding
    # the ordinary charge into the second sum avoids a third callback.
    s, x, y, xx, xy, yy, u, v, w, t = _diff(hi, lo)
    f = (0, 0, 12*s+6*y+2*yy, 0, 12*x+6*xy+2*w, 6*y+6*yy+3*t,
         0, 12*xx+6*v, 6*xy+6*w, 4*yy+6*t)
    g = (-12*hi[0], -12*hi[1], f[2]-12*hi[2], -12*hi[3], f[4]-12*hi[4],
         f[5]-12*hi[5], -12*hi[6], f[7]-12*hi[7], f[8]-12*hi[8], f[9]-12*hi[9])
    if not (u or v or w or t):
        return (cubic(n, p, q, r, f) - cubic(n, a, b, d, g))//12
    tail = (0, 12*u, 6*v, 4*w, 3*t)
    return (fourth(n, p, q, r, f+tail, cubic)
            - fourth(n, a, b, d, g+tail, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Compare two rounded lines and sum the selected charges exactly."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    # Reduce to y <= z or y == z. A strict upper bound uses z-1.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        q -= r
    equal = rel in ("==", "!=")
    if n <= 4:
        return _few(0, n, a, b, d, p, q, r, yes, no, equal)
    if yes == no:
        return cubic(n, a, b, d, yes) if any(yes) else 0

    # Flooring the intercept after removing a common slope/divisor factor
    # leaves every floor unchanged, including at negative positions.
    g = gcd(a, d)
    h = g if a == p and d == r else gcd(p, r)
    if g > 1:
        a, b, d = a//g, b//g, d//g
    if h > 1:
        p, q, r = p//h, q//h, r//h
    if n <= d:
        a, b, d = _straight(n, a, b, d)
    if n <= r:
        p, q, r = _straight(n, p, q, r)
    A, B, unit = p*d-a*r, q*d-b*r, d*r
    # A*x+B is the unrounded right-minus-left gap in units of 1/(d*r).
    low, high = B, B+A*(n-1)
    if A < 0:
        low, high = high, low
    if high <= -unit or (equal and low >= unit):
        return cubic(n, a, b, d, no) if any(no) else 0
    if low >= 0 and (not equal or high == 0):
        return cubic(n, a, b, d, yes) if any(yes) else 0
    if d > 1 and r > 1 and low >= -unit and high <= 0:
        return _strip(n, a, b, d, p, q, r, yes, no, A, B, cubic, fourth)
    if d > 1 and r > 1 and equal and low >= 0 and high <= unit:
        return _strip(n, a, b, d, p, q-r, r, no, yes, A, B-unit, cubic, fourth)
    return _split(n, a, b, d, p, q, r, yes, no, equal, A, B, unit, cubic, fourth)


def _split(n, a, b, d, p, q, r, yes, no, equal, A, B, unit, cubic, fourth):
    # Traverse the nonconstant gap from low to high. A cut separates
    # positions strictly below its level from positions at or above it.
    def cut(level):
        i = -((B-level)//A) if A > 0 else (B-level)//(-A)+1
        return 0 if i < 0 else n if i > n else i

    def piece(i, j, hi, lo=None, offset=0):
        if i == j:
            return 0
        if i > j:
            i, j = j, i
        if j-i <= 4:
            return _few(i, j, a, b, d, p, q-offset, r, hi, lo, False)
        if i:
            hi = _move(hi, i)
        if lo is None:
            return cubic(j-i, a, b+a*i, d, hi) if any(hi) else 0
        if i:
            lo = _move(lo, i)
        return _strip(j-i, a, b+a*i, d, p, q+p*i-offset, r, hi, lo,
                      A, B+A*i-offset*d, cubic, fourth)

    start, end = (0, n) if A > 0 else (n, 0)
    if d == 1 or r == 1:
        # For integral left, equality means 0 <= gap < 1. For integral
        # right it means -1 < gap <= 0. Drop the upper cut for <=.
        lower, upper = (0, unit) if d == 1 else (1-unit, 1)
        i, j = cut(lower), cut(upper) if equal else end
        return piece(start, i, no) + piece(i, j, yes) + piece(j, end, no)
    left_edge, zero = cut(1-unit), cut(0)
    result = piece(start, left_edge, no) + piece(left_edge, zero, yes, no)
    if not equal:
        return result + piece(zero, end, yes)
    # On the positive side the shifted z-1 equals y precisely at a miss.
    right_edge = cut(unit)
    return result + piece(zero, right_edge, no, yes, r) + piece(right_edge, end, no)
