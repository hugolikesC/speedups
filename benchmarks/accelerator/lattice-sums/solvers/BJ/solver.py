"""Compare two rounded lines using oriented strips and local coordinates.

Shift the second line down one unit for a strict comparison, and exchange
the charges for a complement. This leaves y <= z or y == z. Write P for
the yes charge minus the no charge. Its primitive H satisfies
H(x,t) - H(x,t-1) = 12 P(x,t), including at negative integers.

Let g be the unrounded second line minus the first. On -1 < g < 0,
z is y or y-1. The full charge times 12 is therefore
    12 yes(x,y) + H(x,z) - H(x,y).
Equality also has a strip at 0 <= g < 1. There z is y or y+1, giving
    12 no(x,y) + H(x,y) - H(x,z-1).
At g=0 either identity works. Outside the strips the charge is fixed.
Evaluate each strip from its own origin so only two sums are needed,
regardless of its offset. The total work uses at most two strips.
"""

from math import gcd


def _diff(u, v):
    if not any(v):
        return u
    return (u[0]-v[0], u[1]-v[1], u[2]-v[2], u[3]-v[3], u[4]-v[4],
            u[5]-v[5], u[6]-v[6], u[7]-v[7], u[8]-v[8], u[9]-v[9])


def _value(c, x, y):
    return (c[0] + x*(c[1] + x*(c[3] + x*c[6]))
            + y*(c[2] + x*(c[4] + x*c[7]) + y*(c[5] + x*c[8] + y*c[9])))


def _shift(c, k):
    """Coefficients of P(x+k,y) without changing the rounded ordinate."""
    s, u, v, i, j, w, f, g, h, t = c
    return (s+k*(u+k*(i+k*f)), u+k*(2*i+3*k*f), v+k*(j+k*g),
            i+3*k*f, j+2*k*g, w+k*h, f, g, h, t)


def _linear(n, left, slope, offset, width, equal, yes, no, cubic):
    """Accept nonnegative gaps, with an exclusive upper bound for equality."""
    if slope < 0:
        slope = -slope
        if equal:
            offset = width-1-offset
        else:
            offset = -1-offset
            yes, no = no, yes
    last = offset + (n-1)*slope
    if last < 0 or (equal and offset >= width):
        return cubic(n, *left, no) if any(no) else 0
    lo = 0 if offset >= 0 else (-1-offset)//slope+1
    hi = n if not equal or last < width else (width-1-offset)//slope+1
    if lo == 0 and hi == n:
        return cubic(n, *left, yes) if any(yes) else 0
    answer = cubic(n, *left, no) if any(no) else 0
    if lo < hi:
        a, b, d = left
        delta = _diff(yes, no)
        answer += cubic(hi-lo, a, b+a*lo, d, _shift(delta, lo) if lo else delta)
    return answer


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return cubic(n, *left, yes) if any(yes) else 0
    a, b, d = left
    p, q, r = right
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        q -= r
    equal = rel in ("==", "!=")
    if n <= 6:
        answer = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            answer += _value(yes if y == z or (not equal and y < z) else no, x, y)
        return answer

    # If y is affine, z >= y iff p*x+q-r*y >= 0. If z is affine,
    # use d*(z+1)-1-(a*x+b) >= 0. Equality adds a width bound.
    if a % d == 0:
        return _linear(n, left, p-r*(a//d), q-r*(b//d), r, equal, yes, no, cubic)
    if p % r == 0:
        return _linear(n, left, d*(p//r)-a, d*(q//r+1)-1-b, d, equal, yes, no, cubic)

    # Orient the gap so it increases. For <=, reflection about -1/2
    # preserves the strip and exchanges the two constant sides.
    if d == r:
        rate, start, unit = p-a, q-b, d
    else:
        rate, start, unit = p*d-a*r, q*d-b*r, d*r
    if not rate and not start:
        return cubic(n, a, b, d, yes) if any(yes) else 0
    reverse = rate < 0
    if reverse:
        rate = -rate
        start = -start if equal else -unit-start
    head = yes if reverse and not equal else no
    tail = no if reverse or equal else yes
    upper = unit if equal else 0
    if start >= upper:
        return cubic(n, a, b, d, tail) if any(tail) else 0
    last = start + rate*(n-1)
    if last <= -unit:
        return cubic(n, a, b, d, head) if any(head) else 0
    if not rate:
        # Equal slopes have the same reduced period. Round the intercepts
        # down in reduced units. A phase gap of one (or period-1) leaves
        # just one exceptional residue of the left numerator per period.
        common = gcd(a, d)
        period = d//common
        base = b//common
        gap = q//(r//period) - base
        if not gap or abs(gap) == period:
            chosen = no if gap else yes
            return cubic(n, a, b, d, chosen) if any(chosen) else 0
        if abs(gap) in (1, period-1):
            near = abs(gap) == 1
            target = period-1 if (gap > 0) == near else 0
            usual, rare = (yes, no) if near else (no, yes)
            answer = cubic(n, a, b, d, usual) if any(usual) else 0
            stride = a//common
            k = ((target-base)*pow(stride, -1, period)) % period
            if k >= n:
                return answer
            y = (stride*k+base)//period
            delta = _diff(rare, usual)
            if k+period >= n:
                return answer + _value(delta, k, y)
            # On this progression x=k+period*t and y grows by stride.
            s, u, v, i, j, w, f, g, h, t = _shift(delta, k) if k else delta
            m = period
            weights = (s, u*m, v, i*m*m, j*m, w, f*m*m*m, g*m*m, h*m, t)
            return answer + cubic((n-1-k)//m+1, stride, y, 1, weights)
    lo = 0 if start > -unit else (-unit-start)//rate+1
    hi = n if last < upper else (upper-1-start)//rate+1

    # If the strip reaches n, incorporate the entire charge inside the
    # primitive pair. Otherwise charge the tail everywhere and correct
    # only the prefix and the strips. For equality the two tails agree.
    full = hi == n
    delta = _diff(yes, no)
    if full:
        answer = cubic(lo, a, b, d, head) if lo and any(head) else 0
    elif lo and not equal and not any(head):
        answer = cubic(n-lo, a, b+a*lo, d, _shift(tail, lo))
    else:
        answer = cubic(n, a, b, d, tail) if any(tail) else 0
        if lo and not equal:
            before = cubic(lo, a, b, d, delta)
            answer += before if reverse else -before
    if hi-lo <= 8:
        # Inside a strip either normalized test accepts exactly the ties.
        for x in range(lo, hi):
            y = (a*x+b)//d
            hit = y == (p*x+q)//r
            if full:
                answer += _value(yes if hit else no, x, y)
            elif hit == (equal or reverse):
                cost = _value(delta, x, y)
                answer += cost if hit else -cost
        return answer

    # Positive original gaps come first on reversal. An endpoint tie
    # can stay in its neighboring strip, avoiding a separate sum.
    cut = lo
    if equal and start < 0:
        cut = hi if last <= 0 else (-1-start)//rate+1
    while lo < hi:
        first = lo < cut
        positive = equal and first == reverse
        end = cut if first else hi
        count = end-lo
        s, u, v, i, j, w, f, g, h, t = _shift(delta, lo) if lo else delta
        poly = (0, 0, 12*s+6*v+2*w, 0, 12*u+6*j+2*h, 6*(v+w)+3*t,
                0, 12*i+6*g, 6*(j+h), 4*w+6*t)
        high = (0, 12*f, 6*g, 4*h, 3*t) if f or g or h or t else ()
        left_poly = poly
        lb = b + a*lo
        rb = q + p*lo
        if positive:
            rb -= r
        if full:
            extra = no if positive else yes
            if not any(yes if positive else no):
                lb -= d
            elif any(extra):
                if lo:
                    extra = _shift(extra, lo)
                k = 12 if positive else -12
                left_poly = (k*extra[0], k*extra[1], k*extra[2]+poly[2], k*extra[3],
                             k*extra[4]+poly[4], k*extra[5]+poly[5], k*extra[6],
                             k*extra[7]+poly[7], k*extra[8]+poly[8], k*extra[9]+poly[9])
        elif not positive and (reverse or equal):
            # Subtracting the no baseline changes H(y) into H(y-1).
            lb -= d
        if high:
            sy = fourth(count, a, lb, d, left_poly+high, cubic)
            sz = fourth(count, p, rb, r, poly+high, cubic)
        else:
            sy = cubic(count, a, lb, d, left_poly)
            sz = cubic(count, p, rb, r, poly)
        answer += (sy-sz if positive else sz-sy)//12
        lo = end
    return answer
