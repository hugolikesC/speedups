"""Sum two rates using the order of the unrounded lines and one primitive.

For P=yes-no take F(x,t)-F(x,t-1)=12*P(x,t). Write U,V for the
unrounded lines, y,z for their floors. In -1 < V-U <= 0, equality
pays the correction F(z)-F(y-1) in scaled units. In 0 <= V-U < 1
it pays F(y)-F(z-1). Outside these strips the correction vanishes.

Both formulas agree at a tie. Their difference is 2*(H(z)-H(y)),
where H=F-6*P. Thus a crossing needs only the default rate, one
formula over the entire close interval and a prefix correction.
The number of sums never depends on how often the floors switch.
"""

from math import gcd
from operator import sub


def _shift(c, s):
    """Coefficients of P(x+s,y) to start a sum at a new origin."""
    k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (k + s*(x + s*(xx + s*xxx)), x + s*(2*xx + 3*s*xxx),
            y + s*(xy + s*xxy), xx + 3*s*xxx, xy + 2*s*xxy,
            yy + s*xyy, xxx, xxy, xyy, yyy)


def _affine(n, a, b, d):
    # A residual advances by zero or one per row. If it never steps
    # or steps every time, use the exact integral slope on this range.
    rem = a % d
    if not rem:
        return a // d
    if n <= d:
        if rem*(n-1) + b % d < d:
            return a // d
        if (d-rem)*(n-1) <= b % d:
            return a // d + 1


def _few(lo, hi, a, b, d, p, q, r, equal, yes, no):
    """Evaluate at most four positions. A missing rate means zero."""
    value = 0
    for i in range(lo, hi):
        j = (a*i + b)//d
        z = (p*i + q)//r
        take = j == z if equal else j <= z
        c = yes if take else no
        if c:
            k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
            value += (k + i*(x + i*(xx + i*xxx))
                      + j*(y + i*(xy + i*xxy) + j*(yy + i*xyy + j*yyy)))
    return value


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    if yes == no:
        return cubic(n, a, b, d, yes) if any(yes) else 0
    p, q, r = right
    # Normalize to equality or <=. Strict order compares to z-1.
    equal = rel == "==" or rel == "!="
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel == "<" or rel == ">=":
        q -= r
    if n <= 4:
        return _few(0, n, a, b, d, p, q, r, equal, yes, no)

    u = _affine(n, a, b, d)
    v = _affine(n, p, q, r) if u is None else None
    if u is not None or v is not None:
        # With one integral slope the condition is just T>=0 for <=,
        # or 0<=T<width for equality. Use the last integer of a cell
        # when moving the right-hand integer line to the left.
        if u is not None:
            a, b, d = u, b//d, 1
            slope, start, width = p - r*a, q - r*b, r
        else:
            slope, start, width = d*v - a, d*(q//r + 1) - 1 - b, d
        if slope < 0:
            slope = -slope
            if equal:
                start = width - 1 - start
            else:
                start = -1 - start
                yes, no = no, yes
        if not slope:
            c = yes if start >= 0 and (not equal or start < width) else no
            return cubic(n, a, b, d, c) if any(c) else 0
        lo = max(0, -(start//slope))
        hi = min(n, -((start-width)//slope)) if equal else n
        if lo >= hi:
            return cubic(n, a, b, d, no) if any(no) else 0
        if lo == 0 and hi == n:
            return cubic(n, a, b, d, yes) if any(yes) else 0
        base = cubic(n, a, b, d, no) if any(no) else 0
        delta = tuple(map(sub, yes, no))
        if lo:
            delta = _shift(delta, lo)
        return base + cubic(hi-lo, a, b+a*lo, d, delta)

    # Orient the gap to increase with x. Reversal reflects equality
    # about zero and the <= strip about its midpoint -1/2.
    slope, start, width = p*d - a*r, q*d - b*r, d*r
    if not slope:
        if not start:
            return cubic(n, a, b, d, yes) if any(yes) else 0
        # In lowest terms both slopes use the same denominator.
        # Truncating a fractional numerator downward preserves the floor.
        g = gcd(a, d)
        a, b, d = a//g, b//g, d//g
        p, q, r = a, q//(r//d), d
        start, width = q-b, d
        if not start:
            return cubic(n, a, b, d, yes) if any(yes) else 0
        # For a one-unit gap only one residue misses equality. For a
        # gap of d-1 only one residue matches. Sum that progression
        # directly in its own index, even for a very long period.
        gap = abs(start)
        if (equal or start < 0) and (gap == 1 or gap == d-1):
            rare_miss = gap == 1
            before, special = (yes, no) if rare_miss else (no, yes)
            result = cubic(n, a, b, d, before) if any(before) else 0
            target = d-1 if (start > 0) == rare_miss else 0
            first = ((target-b) * pow(a, -1, d)) % d
            if first >= n:
                return result
            count = (n-1-first)//d + 1
            change = tuple(map(sub, special, before))
            k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = _shift(change, first)
            ds = d*d
            scaled = (k, d*x, y, ds*xx, d*xy, yy, d*ds*xxx, ds*xxy, d*xyy, yyy)
            return result + cubic(count, a, (a*first+b)//d, 1, scaled)
    reverse = slope < 0
    if reverse:
        slope = -slope
        start = -start if equal else -width-start
    end = start + slope*(n-1)
    if end <= -width or start >= (width if equal else 0):
        take = not equal and (reverse if end <= -width else not reverse)
        c = yes if take else no
        return cubic(n, a, b, d, c) if any(c) else 0

    # Bracket each cut first. A constant gap never requires division.
    lo = 0 if start > -width else (-width-start)//slope + 1
    mid = 0 if start >= 0 else n if end <= 0 else -(start//slope)
    hi = (n if end < width else -((start-width)//slope)) if equal else mid
    size = hi - lo
    full = size == n
    prefix = mid - lo if mid < hi else 0
    negative = not equal or (reverse if mid < hi else not reverse)

    # For a partial strip use the suffix rate everywhere and correct
    # a different uniform prefix once. If the suffix is empty, start
    # with the prefix rate. Both outside regions reject equality.
    delta = tuple(map(sub, yes, no))
    result = 0
    if not full:
        use_yes = not equal and (reverse if hi == n else not reverse)
        c = yes if use_yes else no
        if any(c):
            result = cubic(n, a, b, d, c)
        sign = -1 if use_yes else 1
        if not equal and lo and hi < n:
            result += sign * cubic(lo, a, b, d, delta)
        if not size:
            return result
        if size <= 4:
            return result + sign * _few(lo, hi, a, b, d, p, q, r, equal,
                                        None if use_yes else delta, delta if use_yes else None)
        if lo:
            delta = _shift(delta, lo)
            b += a*lo
            q += p*lo

    # F has no pure x terms. If P has degree at most two, both F
    # and H fit the cheaper cubic routine.
    k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = delta
    high = (0, 12*xxx, 6*xxy, 4*xyy, 3*yyy) if xxx or xxy or xyy or yyy else ()
    f = (0, 0, 12*k+6*y+2*yy, 0, 12*x+6*xy+2*xyy, 6*y+6*yy+3*yyy,
         0, 12*xx+6*xxy, 6*xy+6*xyy, 4*yy+6*yyy) + high

    # For full coverage absorb the ordinary rate in the left primitive.
    # Otherwise a one-cell shift removes the already charged rate.
    g = f
    offset = b
    if full:
        c, scale = (yes, -12) if negative else (no, 12)
        if any(c):
            g = tuple(t + scale*w for t, w in zip(f, c)) + high
    elif negative != use_yes:
        offset -= d
    right_b = q if negative else q-r
    if high:
        value = (fourth(size, p, right_b, r, f, cubic)
                 - fourth(size, a, offset, d, g, cubic))
    else:
        value = cubic(size, p, right_b, r, f) - cubic(size, a, offset, d, g)
    if prefix:
        # H's pure x terms cancel in the difference.
        h = (0, 0, 12*k+2*yy, 0, 12*x+2*xyy, 6*y+3*yyy,
             0, 12*xx, 6*xy, 4*yy) + high
        if high:
            value += 2 * (fourth(prefix, a, b, d, h, cubic)
                          - fourth(prefix, p, q, r, h, cubic))
        else:
            value += 2 * (cubic(prefix, a, b, d, h) - cubic(prefix, p, q, r, h))
    return result + (value if negative else -value) // 12
