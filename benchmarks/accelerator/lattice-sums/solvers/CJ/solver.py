"""Single-pass partition for comparing two floor lines.

When the unrounded lines are a unit apart the choice is fixed.
Each closer strip needs just two sums including the baseline charge.
Local coordinates avoid subtracting whole prefixes. The two possible
boundary strips and the two outer intervals cost at most six calls.
"""

_ZERO = (0,) * 10


def _tiny(n, start, left, right, same, yes, no):
    a, b, d = left
    p, q, r = right
    result = 0
    for x in range(start, start+n):
        y, z = (a*x+b)//d, (p*x+q)//r
        take = y == z if same else y <= z
        i, j, k, l, m, o, u, v, w, t = yes if take else no
        result += i+x*(j+x*(l+x*u)) + y*(k+x*(m+x*v)+y*(o+x*w+y*t))
    return result


def _shift(c, h):
    """Rebase only x, so the original floor values and all ties survive."""
    i, j, k, l, m, o, u, v, w, t = c
    return (i+h*(j+h*(l+h*u)), j+h*(2*l+3*h*u), k+h*(m+h*v),
            l+3*h*u, m+2*h*v, o+h*w, u, v, w, t)


def _fixed(n, start, left, c, cubic):
    if not n or c == _ZERO:
        return 0
    if not start:
        return cubic(n, *left, c)
    a, b, d = left
    return cubic(n, a, b+a*start, d, _shift(c, start))


def _pair(n, a, b, c, d, yes, no):
    """Parallel lines and linear charges. Reduce both quadratics together.

    Start with twice the yes charge. Its correction is Q(x,z)-Q(x,y)
    for Q(x,t)=t*(A+2*B*x+C*t). Absorb the remaining 2*yes[2]*y by
    using A-2*H instead of A in the subtracted polynomial. Here b
    belongs to z, c to y. The even coefficient difference persists.
    """
    C = yes[2]-no[2]
    B = yes[1]-no[1]
    A = 2*(yes[0]-no[0])+C
    H = yes[2]
    result = n*(2*yes[0]+(n-1)*yes[1])
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        w, c = divmod(c, d)
        if 2*a > d:
            # -floor(t/d) = floor((d-1-t)/d).
            u, a = -1-u, d-a
            v, b, w, c = -v, d-1-b, -w, d-1-c
            A, H, B = -A, -H, -B
        # A single division gives both heights. The second remainder
        # differs by less than d, so it needs at most one carry.
        m, tail = divmod(a*(n-1)+b, d)
        tail += c-b
        k = m-1 if tail < 0 else m+1 if tail >= d else m
        p, q = v+m, w+k
        G = B+u*C
        # Charge the upper edges u*x+p and u*x+q. Their x² terms cancel.
        if p == q:
            result += n*H*(2*q+(n-1)*u)
        else:
            result += n*((p-q)*(A+C*(p+q)+(n-1)*G) + H*(2*q+(n-1)*u))
        if not (m or k):
            return result//2

        # The j-th missing strip costs A+(2*v+2*j+1)*C+2*G*x
        # per column before ceil((d*(j+1)-b)/a). Negating that
        # prefix gives a new Q in j and the prefix length.
        A, H, B, C = G-A-(2*v+1)*C, (w-v)*C-H, -C, -G
        shift = d+a-1
        a, b, c, d = d, shift-b, shift-c, a
        # The two heights differ by at most one. Remove the unmatched
        # row so the common quadratic cancels again. At least halve d.
        if m > k:
            y = (a*k+b)//d
            result += y*(A+2*B*k+C*y)
            n = k
        elif m < k:
            y = (a*m+c)//d
            result -= y*(A-2*H+2*B*m+C*y)
            n = m
        else:
            n = m
        if n <= 1:
            if n:
                p, q = b//d, c//d
                result += (p-q)*(A+C*(p+q))+2*H*q
            return result//2


def _strip(n, start, left, right, yes, no, cubic, fourth):
    """Here z is y or y-1, with the yes charge at equality."""
    if n <= 4:
        return _tiny(n, start, left, right, False, yes, no)
    a, b, d = left
    p, q, r = right
    if start:
        b += a*start
        q += p*start
        yes, no = _shift(yes, start), _shift(no, start)

    # F(t)-F(t-1)=12*(yes(t)-no(t)), holding x fixed. Thus the full
    # charge times 12 is 12*yes(y)-F(y)+F(z), even at negative levels.
    i, j, k, l, m, o, u, v, w, t = yes
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = no
    y, xy, yy = k-y, m-xy, o-yy
    xxx, xxy, xyy, yyy = u-xxx, v-xxy, w-xyy, t-yyy
    A = 12*(i-s)+6*y+2*yy
    B = 12*(j-x)+6*xy+2*xyy
    C = 6*y+6*yy+3*yyy
    D = 12*(l-xx)+6*xxy
    E = 6*(xy+xyy)
    F = 4*yy+6*yyy
    L = (12*i, 12*j, 12*k-A, 12*l, 12*m-B, 12*o-C, 12*u, 12*v-D, 12*w-E, 12*t-F)
    R = (0, 0, A, 0, B, C, 0, D, E, F)
    if not (xxx or xxy or xyy or yyy):
        return (cubic(n, a, b, d, L) + cubic(n, p, q, r, R))//12
    L += (0, -12*xxx, -6*xxy, -4*xyy, -3*yyy)
    R += (0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    return (fourth(n, a, b, d, L, cubic) + fourth(n, p, q, r, R, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return _fixed(n, 0, left, yes, cubic)
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    same = rel in ("==", "!=")
    p, q, r = right
    if rel in ("<", ">="):
        q -= r
        right = (p, q, r)
    if n <= 4:
        return _tiny(n, 0, left, right, same, yes, no)

    a, b, d = left
    # A constant or unit-denominator line makes z-y a single floor.
    # Otherwise track the signed gap V-U in units of 1/scale.
    exact = not a or not p or d == 1 or r == 1
    if exact:
        if not a or d == 1:
            step, low, scale = p-(a//d)*r, q-(b//d)*r, r
        else:
            step, low, scale = (p//r)*d-a, (q//r)*d+d-1-b, d
    elif d == r:
        step, low, scale = p-a, q-b, d
    else:
        step, low, scale = p*d-a*r, q*d-b*r, d*r
    high = low + step*(n-1)
    reverse = step < 0
    if reverse:
        low, high, step = high, low, -step
    if exact:
        if high < 0 or (same and low >= scale):
            return _fixed(n, 0, left, no, cubic)
        i = 0 if low >= 0 else -(low//step)
        j = -((low-scale)//step) if same and high >= scale else n
        if reverse:
            i, j = n-j, n-i
        return (_fixed(i, 0, left, no, cubic) + _fixed(j-i, i, left, yes, cubic)
                + _fixed(n-j, j, left, no, cubic))
    if high <= -scale or (same and low >= scale):
        return _fixed(n, 0, left, no, cubic)
    if low >= 0 and (not same or high == 0):
        return _fixed(n, 0, left, yes, cubic)

    if not step and not any(yes[3:]) and not any(no[3:]):
        if low > 0:
            yes, no = no, yes
            q -= r
        if d != r:
            a, b, q, d = a*r, b*r, q*d, d*r
        return _pair(n, a, q, b, d, yes, no)

    # Only divide for thresholds actually crossed. Locate intervals
    # in increasing gap order and map them back to the original x axis.
    first = (-scale-low)//step+1 if low < -scale else 0
    mid = n if high <= 0 else 0 if low >= 0 else -(low//step)
    result = 0
    if first:
        result = _fixed(first, n-first if reverse else 0, left, no, cubic)
    if mid > first:
        result += _strip(mid-first, n-mid if reverse else first, left, right,
                         yes, no, cubic, fourth)
    end = mid
    if same:
        # In the other strip z is y or y+1. Swapping outcomes and
        # shifting z down by one lets the same primitive handle both.
        end = -((low-scale)//step) if high > scale else n
        if end > mid:
            result += _strip(end-mid, n-end if reverse else mid, left, (p, q-r, r),
                             no, yes, cubic, fourth)
    if end < n:
        result += _fixed(n-end, 0 if reverse else end, left, no if same else yes, cubic)
    return result
