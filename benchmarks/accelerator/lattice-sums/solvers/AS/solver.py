"""Compare two floors by locating the possible ties in their integer gap.

For unrounded U and V put T = d*r*(V-U). Since each remainder is an
integer, T - d*r*(z-y) lies between r-d*r and d*r-d. In particular,
equality of the floors requires r-d*r <= T <= d*r-d. The right
floor can be larger only at T >= r, and smaller only at T <= -d.
These bounds leave no uncertain strict comparison if one line is integral.

Use ordinary cubic sums on fixed choices. A jump can skip a whole band or
leave just one undecided position, which we fold into a neighbouring run.
Long ambiguous intervals use two single-line sums in local coordinates,
independent of the number of changes or either line's period.
"""


def _move(c, t):
    """Translate x to x+t while leaving y as the actual rounded value."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s+t*(x+t*(xx+t*xxx)), x+t*(2*xx+3*t*xxx), y+t*(xy+t*xxy),
            xx+3*t*xxx, xy+2*t*xxy, yy+t*xyy, xxx, xxy, xyy, yyy)


def _point(c, x, y):
    s, u, v, w, e, f, g, h, i, j = c
    return (s + x*(u+x*(w+x*g)) + y*(v+x*(e+x*h)+y*(f+x*i+y*j)))


def _band(start, end, a, b, d, p, q, r, hit, miss, cubic, fourth):
    """Here z is either y or y-1. Charge hit when z=y, miss otherwise."""
    n = end - start
    if n <= 4:
        ans = 0
        for x in range(start, end):
            y = (a*x+b)//d
            ans += _point(hit if p*x+q >= r*y else miss, x, y)
        return ans
    if start:
        b += a*start
        q += p*start
        hit = _move(hit, start)
        miss = _move(miss, start)

    # If F(x,y)-F(x,y-1) = k*(hit-miss), the cost times k is
    # k*hit(x,y) - F(x,y) + F(x,z). Fold the usual charge into the
    # left call. Only a difference of degree three needs quartic sums.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = hit
    u, v, w = s-miss[0], x-miss[1], y-miss[2]
    if hit[3:] == miss[3:]:
        if not w:
            base = (s, x, y-u, xx, xy-v, yy, xxx, xxy, xyy, yyy)
            f = (0, 0, u, 0, v, 0, 0, 0, 0, 0)
            return cubic(n, a, b, d, base) + cubic(n, p, q, r, f)
        h = 2*u+w
        base = (2*s, 2*x, 2*y-h, 2*xx, 2*(xy-v), 2*yy-w,
                2*xxx, 2*xxy, 2*xyy, 2*yyy)
        f = (0, 0, h, 0, 2*v, w, 0, 0, 0, 0)
        return (cubic(n, a, b, d, base) + cubic(n, p, q, r, f))//2

    e, g, h = xx-miss[3], xy-miss[4], yy-miss[5]
    i, j, k, m = xxx-miss[6], xxy-miss[7], xyy-miss[8], yyy-miss[9]
    f2, f4, f5 = 12*u+6*w+2*h, 12*v+6*g+2*k, 6*(w+h)+3*m
    f7, f8, f9 = 12*e+6*j, 6*(g+k), 4*h+6*m
    f = (0, 0, f2, 0, f4, f5, 0, f7, f8, f9)
    base = (12*s, 12*x, 12*y-f2, 12*xx, 12*xy-f4, 12*yy-f5,
            12*xxx, 12*xxy-f7, 12*xyy-f8, 12*yyy-f9)
    if not (i or j or k or m):
        return (cubic(n, a, b, d, base) + cubic(n, p, q, r, f))//12
    base += (0, -12*i, -6*j, -4*k, -3*m)
    f += (0, 12*i, 6*j, 4*k, 3*m)
    return (fourth(n, a, b, d, base, cubic) + fourth(n, p, q, r, f, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    if yes == no:
        return cubic(n, a, b, d, yes) if any(yes) else 0

    # Reduce each complement to equality or one strict comparison.
    if rel in ("!=", "<=", ">="):
        yes, no = no, yes
    same = rel == "==" or rel == "!="
    less = rel == "<" or rel == ">="
    if n <= 3:
        ans = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            ok = y == z if same else y < z if less else y > z
            ans += _point(yes if ok else no, x, y)
        return ans

    # Replace a constant fractional part by zero. This tightens the
    # comparison bounds and preserves all evaluations of the charges.
    if d != 1 and a % d == 0:
        a, b, d = a//d, b//d, 1
    if r != 1 and p % r == 0:
        p, q, r = p//r, q//r, 1

    slope, gap, unit = p*d-a*r, q*d-b*r, d*r
    reverse = slope < 0
    if reverse:
        slope, gap = -slope, -gap
        low, high = d, r
    else:
        low, high = r, d
    last = gap + slope*(n-1)
    # After orientation the gap is nondecreasing. Bound an inclusive
    # band [lo,hi] in gap units and the two known choices outside it.
    if same:
        if gap > -high and last < low:
            return cubic(n, a, b, d, yes) if any(yes) else 0
        lo, hi = low-unit, unit-high
        first = final = no
    elif less != reverse:
        lo, hi = low, unit-high
        first, final = no, yes
    else:
        lo, hi = low-unit, -high
        first, final = yes, no

    if gap > hi:
        return cubic(n, a, b, d, final) if any(final) else 0
    if last < lo:
        return cubic(n, a, b, d, first) if any(first) else 0
    # Division occurs only if an endpoint is outside and the other is
    # inside or beyond the band, so the divisor is strictly positive.
    start = (lo-gap-1)//slope+1 if gap < lo else 0
    end = (hi-gap)//slope+1 if last > hi else n

    if not same and end == start+1:
        # Classify the lone position with one division. The right floor
        # is below y for offset < 0 and above y for offset >= r.
        y = (a*start+b)//d
        offset = p*start+q-r*y
        ok = offset >= r if less else offset < 0
        if ok == (first is yes):
            start = end
        else:
            end = start
    if same and end-start <= 4:
        # A narrow crossing needs only one long sum and at most four
        # point corrections, including a possible exact tie.
        ans = cubic(n, a, b, d, no) if any(no) else 0
        for x in range(start, end):
            y = (a*x+b)//d
            if 0 <= p*x+q-r*y < r:
                ans += _point(yes, x, y) - _point(no, x, y)
        return ans

    ans = cubic(start, a, b, d, first) if start and any(first) else 0
    if end < n and any(final):
        if n-end == 1:
            ans += _point(final, end, (a*end+b)//d)
        else:
            ans += cubic(n-end, a, b+a*end, d, _move(final, end) if end else final)
    if start == end:
        return ans
    if not same:
        if less:
            return ans + _band(start, end, a, b, d, p, q-r, r, yes, no, cubic, fourth)
        return ans + _band(start, end, a, b, d, p, q, r, no, yes, cubic, fourth)

    if d == 1 or r == 1:
        # With an integral line the entire possible equality band ties.
        if any(yes):
            ans += cubic(end-start, a, b+a*start, d, _move(yes, start) if start else yes)
        return ans

    # At negative V-U compare y to z. At positive V-U compare y to z-1
    # with the arms swapped. An exact zero can go on either side.
    cut = start if gap >= 0 else end if last <= 0 else -(gap//slope)
    if reverse:
        neg, pos = (cut, end), (start, cut)
    else:
        neg, pos = (start, cut), (cut, end)
    if neg[0] < neg[1]:
        ans += _band(*neg, a, b, d, p, q, r, yes, no, cubic, fourth)
    if pos[0] < pos[1]:
        ans += _band(*pos, a, b, d, p, q-r, r, no, yes, cubic, fourth)
    return ans
