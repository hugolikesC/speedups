"""Sum clock disagreements without expanding a quartic.

Before the master catches the checker, z is either y or y+1. Afterwards
it is y or y-1 until the master has gained a full tick. From then on every
pulse incurs the delay. On either short-gap interval, subtracting primitives
on the two lines selects exactly the missing or extra tick.

Our primitive Q(x,L) sums (A+B*x+C*j)^3 from j=0 to L-1, with the signed
polynomial extension for negative L. Its forward difference is a single
cube of a linear form. Strip reduction preserves this form, so each step
carries only A, B and C. The recurrence halves the divisor or better.
"""


def _sum(n, a, b, d, A, B, C):
    """Sum the primitive on a reduced line. Here a/d is at least two."""
    result = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        reflected = a+a > d
        if reflected:
            u, a, b = u+1, d-a, d-1-b
        h = (a*(n-1)+b)//d
        r = v-h if reflected else v+h

        # Charge Q at the far straight edge L = u*x+r. The sum of cubes
        # gives 8Q = L*T*(T² + C²*(L²-1)), T = 2*(A+B*x)+C*(L-1).
        # Center x on j = 2*x-(n-1). Then 2L = m+u*j and 2T = t+w*j.
        # Odd powers of j cancel. All contributions are scaled by 128.
        m = 2*r + u*(n-1)
        w = 2*B + C*u
        t = 4*A + 2*B*(n-1) + C*(m-2)
        cm, cu = C*m, C*u
        g = t*t + cm*cm - 4*C*C
        k = w*w + cu*cu
        s2 = n*(n*n-1)//3
        s4 = s2*(3*n*n-7)//5
        result += (m*t*(n*g+s2*k) + (m*w+u*t)*2*s2*(t*w+cm*cu)
                   + u*w*(s2*g+s4*k))
        if not h:
            return result // 128

        # Level z is missing from the edge for x < floor((d*z+offset)/a).
        # The correction is a signed cube. Fold its sign into the linear
        # form and exchange coordinates to get the next Q(z,length).
        # A reflected edge needs j=u*x+v-1-z added back, while an
        # increasing residual needs j=u*x+v+z subtracted.
        offset = d-b+a-1
        if reflected:
            A, B, C = A+C*(v-1), -C, B+C*u
        else:
            A, B, C = -A-C*v, -C, -B-C*u
        if h <= 2:
            length = offset//a
            t = 2*A+C*(length-1)
            tail = length*t*(t*t+C*C*(length*length-1))
            if h == 2:
                length = (offset+d)//a
                t = 2*(A+B)+C*(length-1)
                tail += length*t*(t*t+C*C*(length*length-1))
            return result//128 + tail//8
        n, a, b, d = h, d, offset, a


def _strip(n, a, b, p, q, d, A, B):
    """Sum Q on the higher clock minus Q on the lower one, with C=16."""
    v, b = divmod(b, d)
    w, q = divmod(q, d)
    # Both rates have the same nearest integer, zero or one. Reflect
    # both residuals together if their closest integer is one.
    if a+a > d:
        a, p = d-a, d-p
        b, q = d-1-b, d-1-q
        high, low = A+16*(v-1), A+16*(w-1)
        slope, direction = B+16, -1
    else:
        high, low = -A-16*v, -A-16*w
        slope, direction = B, 1
    h = (a*(n-1)+b)//d
    k = (p*(n-1)+q)//d

    # The straight edges are parallel and differ by the final tick gap.
    # They cancel or leave just one cube per position. Pair around the
    # midpoint of the interval to sum this cubic in constant time.
    result = 0
    if v + direction*h != w + direction*k:
        t = 2*A + 32*(w+direction*k) + slope*(n-1)
        result = n*t*(t*t+slope*slope*(n*n-1))//8

    # Only the two residual prefix sums require separate reductions.
    C = -direction*slope
    if h:
        result += _sum(h, d, d-b+a-1, a, high, -16, C)
    if k:
        result -= _sum(k, d, d-q+p-1, p, low, -16, C)
    return result


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, _ = right
    priority = yes[9]//4096
    if n == 1:
        tick = b//d
        return 1 if tick == q//d else 1 + priority*(32+16*tick)**3
    spacing = (16*a)//d
    gap = q-b
    rate = a-p
    cross = (gap+rate-1)//rate
    first = n if n < cross else cross
    # Difference Q(z)-Q(y) takes j=y when the checker is ahead.
    penalty = _strip(first, p, q, a, b, d, 32, -spacing)
    if n > cross:
        apart = (gap+d+rate-1)//rate
        stop = n if n < apart else apart
        # Here Q(y)-Q(z) takes j=y-1. Raise the intercept by 16 and
        # shift both clocks by the same number of ticks at the crossing.
        whole, rem = divmod(a*cross+b, d)
        other = rem + gap - rate*cross
        A = 48 - spacing*cross + 16*whole
        count = stop-cross
        penalty += _strip(count, a, rem, p, other, d, A, -spacing)
        if n > apart:
            # Every remaining pulse disagrees. A single cubic sum suffices.
            whole, rem = divmod(a*apart+b, d)
            A, B = 32 - spacing*apart + 16*whole, -spacing
            coeff = (A**3, 3*A*A*B, 48*A*A, 3*A*B*B, 96*A*B, 768*A,
                     B**3, 48*B*B, 768*B, 4096)
            penalty += cubic(n-apart, a, rem, d, coeff)
    return n + priority*penalty
