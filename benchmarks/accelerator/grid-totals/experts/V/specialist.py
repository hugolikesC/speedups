"""Count tile variants with one mask or an ordered pair of masks.

The price is x*y*(1+s*(y-1)), where s is the number of blend strengths.
Keep six times the sum. A column through mask count t then costs x*F(t)
where F(t) = t*(t+1)*(3+2*s*(t-1)). Only the two coverage ratios and
the byte budget can need a general floor sum. The other five boundaries
are horizontal, integral or have fixed denominator three.
"""


def _flat(z, end, t, s):
    """Columns z < x <= end through the same mask count."""
    return (end-z)*(end+z+1)//2 * t*(t+1)*(3 + 2*s*(t-1))


def _sources(k, z, s):
    """Sum x*F(k-x) over z < x <= k."""
    # Put t=k-x and b=k-z. The prefix through t=b-1 sums F(t) to
    # (b-1)b(b+1)(2+s(b-2))/2. Weighting by b-t instead gives
    # (b-1)b(b+1)(b+2)(5+2s(b-2))/20. Add z times the first sum.
    b = k - z
    v = s * (b-2)
    return (b-1)*b*(b+1) * ((b+2)*(5+2*v) + 10*z*(2+v)) // 20


def _passes(k, z, s):
    """Sum x*F(floor((k-x)/3)) over z < x <= k."""
    # Each level j=1,...,t-1 costs F(j) at three x values averaging
    # k-1-3j. Sum F(j) and j*F(j) by powers through four. The highest
    # level t occupies just x=z+1,...,z+r.
    t, r = divmod(k-z, 3)
    p = (t-1)*t*(t+1)
    v = s * (t-2)
    f = p * (2+v) // 2
    jf = p * (5*(3*t-2) + 4*v*(2*t-1)) // 20
    return 3*((k-1)*f - 3*jf) + r*(2*z+r+1)//2 * t*(t+1)*(3+2*s*(t-1))


def _slope(z, end, a, b, d, s, fourth):
    """Sum through floor((a*x+b)/d) for z < x <= end."""
    n = end - z
    start = z + 1
    if n <= 8:
        # Short pieces at adjacent crossings need no quartic setup.
        total = 0
        for x in range(start, end+1):
            t = (a*x+b)//d
            total += x*t*(t+1)*(3+2*s*(t-1))
        return total
    b += a*start
    t = b // d
    if t == (b+a*(n-1))//d:
        return _flat(z, end, t, s)
    # In local coordinates i=x-start the price is (start+i)*F(t).
    v = 2*s
    u = 3-v
    weights = (0, 0, start*u, 0, u, 3*start, 0, 0, 3, start*v, 0, 0, 0, v, 0)
    return fourth(n, a, b, d, weights)


def solve(width, height, rules, c, cubic, fourth):
    if width < 2 or height < 2:
        return 0
    n, m = width-1, height-1
    xmin, ymin = -rules[0][2], -rules[1][2]
    need, slots = -rules[2][2], rules[3][2]
    r, q = rules[4][0], rules[5][1]
    a, b, budget = rules[6]
    passes = rules[7][2]
    s = c[8]
    if need > slots or xmin + ymin > slots:
        return 0

    # At most six counts on either axis. Price each whole row or whole
    # column using a power sum, avoiding all crossing and callback setup.
    if m <= 6 and m <= n:
        total = 0
        for y in range(ymin, m+1):
            first = max(xmin, need-y, (q*y+m-1)//m)
            last = min(n, slots-y, n*y//r, (budget-b*y)//a, passes-3*y)
            if last >= first:
                total += (last-first+1)*(last+first) * y*(1+s*(y-1))
        return total // 2
    if n <= 6:
        total = 0
        for x in range(xmin, n+1):
            low = max(ymin-1, need-x-1, (r*x-1)//n)
            high = min(m, slots-x, m*x//q, (budget-a*x)//b, (passes-x)//3)
            if high > low:
                total += x * (high*(high+1)*(3+2*s*(high-1))
                              - low*(low+1)*(3+2*s*(low-1)))
        return total // 6

    # Project the real column onto x. Each lower bound on y must lie
    # below every upper bound. The coverage targets r<=m and q<=n
    # ensure r*x/n <= m*x/q, and the byte ratio a/b exceeds one.
    # Keep x in (left,end]. Integer rounding can still give a zero
    # column, in which case upper and excluded prefixes are equal.
    # need <= q+m, so the coverage crossing also implies x >= need-m.
    left = max(xmin-1, (ymin*q-1)//m, (need*q-1)//(m+q),
               (3*need-passes-1)//2)
    end = min(n, slots-ymin, passes-3*ymin, (budget-b*ymin)//a,
              (budget-b*need)//(a-b), slots*n//(n+r),
              passes*n//(n+3*r), budget*n//(a*n+b*r))
    if left >= end:
        return 0

    # Upper bounds have fixed decreasing slopes m/q, 0, -1/3, -1,
    # -a/b. Each cut is the last x where this line still lies below
    # all later lines. Ignore cuts already passed.
    cut = min(end, q, passes*q//(q+3*m), slots*q//(q+m),
              budget*q//(a*q+b*m))
    z = left
    total = 0
    if z < cut:
        total = _slope(z, cut, m, 0, q, s, fourth)
        z = cut
    if z < end:
        cut = min(end, passes-3*m, slots-m, (budget-b*m)//a)
        if z < cut:
            total += _flat(z, cut, m, s)
            z = cut
    if z < end:
        cut = min(end, (3*slots-passes)//2, (3*budget-b*passes)//(3*a-b))
        if z < cut:
            total += _passes(passes, z, s) - _passes(passes, cut, s)
            z = cut
    if z < end:
        cut = min(end, (budget-b*slots)//(a-b))
        if z < cut:
            total += _sources(slots, z, s) - _sources(slots, cut, s)
            z = cut
    if z < end:
        total += _slope(z, end, -a, budget, b, s, fourth)

    # Subtract masks below max(need-x, ymin, r*x/n). The strict
    # inequality at the coverage boundary uses numerator r*x-1.
    z = left
    cut = min(end, need-ymin, need*n//(n+r))
    if z < cut:
        total -= _sources(need-1, z, s) - _sources(need-1, cut, s)
        z = cut
    if z < end:
        cut = min(end, ymin*n//r)
        if z < cut:
            total -= _flat(z, cut, ymin-1, s)
            z = cut
    if z < end:
        total -= _slope(z, end, r, -1, n, s, fourth)
    return total // 6
