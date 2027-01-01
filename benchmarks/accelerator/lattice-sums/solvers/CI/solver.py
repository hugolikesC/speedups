"""Sum charges in the two narrow bands where rounding can change a tie.

Split at unrounded differences -1, 0 and 1, skipping irrelevant cuts.
Within either active band the floors are equal or differ by exactly one.
Use the tie charge plus W(x,z)-W(x,y), with the difference scaled below.
There is only one sum per line in each band. Translating x to start at
the band's first index avoids subtracting long prefixes.

If either floor is affine on a band, equality reduces to one linear test.
Otherwise only the difference between charges needs a discrete primitive.
Identical degree-three terms cancel before integration, so a quadratic
difference, even between two cubics, needs only cubic callbacks.
"""

from math import gcd


def _shift(c, t):
    """Coefficients after x <- x+t, with the floor variable unchanged."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s+t*(x+t*(xx+t*xxx)), x+t*(2*xx+3*t*xxx), y+t*(xy+t*xxy),
            xx+3*t*xxx, xy+2*t*xxy, yy+t*xyy, xxx, xxy, xyy, yyy)


def _value(c, x, y):
    return (c[0]+x*(c[1]+x*(c[3]+x*c[6])) +
            y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    tie = yes if rel in ("==", "<=", ">=") else no
    first = yes if rel in (">", ">=", "!=") else no
    last = yes if rel in ("<", "<=", "!=") else no
    if n <= 4:
        ans = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            ans += _value(tie if y == z else first if y > z else last, x, y)
        return ans

    # T = A*x+B is the scaled unrounded right minus left. Orient T to
    # increase in x. Direction +1 means y is the higher floor for T < 0.
    A, B, unit = p*d-a*r, q*d-b*r, d*r
    direction = 1
    if A < 0:
        A, B, direction = -A, -B, -1
        first, last = last, first
    end = B + A*(n-1)
    if yes == no or (B == 0 and not A):
        return cubic(n, a, b, d, tie) if any(tie) else 0
    if B >= unit or (B >= 0 and last is tie):
        return cubic(n, a, b, d, last) if any(last) else 0
    if end <= -unit or (end <= 0 and first is tie):
        return cubic(n, a, b, d, first) if any(first) else 0

    def plain(lo, hi, c):
        if hi <= lo or not any(c):
            return 0
        if hi == lo+1:
            return _value(c, lo, (a*lo+b)//d)
        return cubic(hi-lo, a, b+a*lo, d, _shift(c, lo) if lo else c)

    def band(lo, hi, other, side):
        m = hi-lo
        if m <= 0:
            return 0
        if other is tie:
            return plain(lo, hi, tie)
        if m <= 8:
            ans = 0
            for x in range(lo, hi):
                y = (a*x+b)//d
                ans += _value(tie if y == (p*x+q)//r else other, x, y)
            return ans

        # Factor out an integer slope. A monotone remainder staying on
        # the same level at both ends stays there throughout the band.
        L, R = b+a*lo, q+p*lo
        for slope, start, den, high, slope2, start2, den2 in (
                (a, L, d, side > 0, p, R, r), (p, R, r, side < 0, a, L, d)):
            u, rem = divmod(slope, den)
            if rem and m > den:
                continue
            v, phase = divmod(start, den)
            if phase+rem*(m-1) >= den:
                if phase < (den-rem)*(m-1):
                    continue
                u += 1
            # The other line must reach the high floor or stay strictly
            # below the low floor plus one. The resulting test is g*x+h >= 0.
            g, h = slope2-den2*u, start2-den2*v
            if not high:
                g, h = -g, den2-1-h
            if g == 0:
                return plain(lo, hi, tie if h >= 0 else other)
            if g > 0:
                cut = lo + min(m, max(0, -(h//g)))
                return plain(lo, cut, other) + plain(cut, hi, tie)
            cut = lo + min(m, max(0, h//(-g)+1))
            return plain(lo, cut, tie) + plain(cut, hi, other)

        same = _shift(tie, lo) if lo else tie
        if tie[1:] == other[1:]:
            # A fixed premium needs only the difference in the floors.
            premium = side*(tie[0]-other[0])
            zc = (0, 0, premium, 0, 0, 0, 0, 0, 0, 0)
            yc = same[:2] + (same[2]-premium,) + same[3:]
            return cubic(m, p, R, r, zc) + cubic(m, a, L, d, yc)
        alt = _shift(other, lo) if lo else other
        # For y high use W(t)-W(t-1) = 12*(same-alt)(t).
        # For z high use W(t)-W(t+1) = 12*(same-alt)(t).
        # Constants of integration cancel. Both identities are polynomial
        # and therefore valid for negative arguments and at zero.
        pos, neg = (same, alt) if side > 0 else (alt, same)
        s, x, y = pos[0]-neg[0], pos[1]-neg[1], pos[2]-neg[2]
        xx, xy, yy = pos[3]-neg[3], pos[4]-neg[4], pos[5]-neg[5]
        xxx, xxy = pos[6]-neg[6], pos[7]-neg[7]
        xyy, yyy = pos[8]-neg[8], pos[9]-neg[9]
        f = 6*side
        t = 12*s + f*y + 2*yy
        u = 12*x + f*xy + 2*xyy
        v = 6*y + f*yy + 3*yyy
        j, k, w = 12*xx + f*xxy, 6*xy + f*xyy, 4*yy + f*yyy
        zc = (0, 0, t, 0, u, v, 0, j, k, w)
        yc = (12*same[0], 12*same[1], 12*same[2]-t, 12*same[3],
              12*same[4]-u, 12*same[5]-v, 12*same[6], 12*same[7]-j,
              12*same[8]-k, 12*same[9]-w)
        if xxx or xxy or xyy or yyy:
            zc += (0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
            yc += (0, -12*xxx, -6*xxy, -4*xyy, -3*yyy)
            return (fourth(m, p, R, r, zc, cubic) +
                    fourth(m, a, L, d, yc, cubic))//12
        return (cubic(m, p, R, r, zc) + cubic(m, a, L, d, yc))//12

    if not A:
        other = first if B < 0 else last
        side = 1 if B < 0 else -1
        if n <= 8:
            return band(0, n, other, side)
        # Parallel schedules have the same reduced slope step/period.
        # Round their intercepts down onto that common grid. The remainder
        # visits each residue once per period, and exactly gap residues
        # disagree, at the bottom if y is higher and at the top otherwise.
        g = gcd(a, d)
        period, base = d//g, b//g
        gap = abs((q*period)//r - base)
        if n % period == 0 and tie[1:] == other[1:]:
            return plain(0, n, tie) + (other[0]-tie[0])*gap*(n//period)
        if gap*2 <= period:
            count, ordinary, rare = gap, tie, other
            origin = 0 if B < 0 else period-gap
        else:
            count, ordinary, rare = period-gap, other, tie
            origin = gap if B < 0 else 0
        if count > 2:
            return band(0, n, other, side)
        ans = plain(0, n, ordinary)
        if not count:
            return ans
        # At most two exceptional progressions, even for a huge period.
        # On one progression x=i+period*t, y=y0+step*t is exactly affine.
        step = a//g
        stride = pow(step, -1, period)
        i = ((origin-base)*stride) % period
        delta = tuple(v-u for v, u in zip(rare, ordinary))
        for _ in range(count):
            if i < n:
                y0 = (step*i+base)//period
                if i+period >= n:
                    ans += _value(delta, i, y0)
                else:
                    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = _shift(delta, i)
                    sq = period*period
                    c = (s, period*x, y, sq*xx, period*xy, yy,
                         sq*period*xxx, sq*xxy, period*xyy, yyy)
                    ans += cubic(1+(n-1-i)//period, step, y0, 1, c)
            i = (i+stride) % period
        return ans

    # Values at +/-unit are already determined. A zero belongs to a
    # band containing ties. Skip a cut if that side always pays tie.
    # There are at most two plain intervals and two active bands. Each
    # uses at most two sums, regardless of either period or the drift.
    mid = min(n, max(0, -(B//A)))
    lo = 0 if first is tie else min(n, max(0, (-unit-B)//A+1))
    hi = n if last is tie else min(n, max(0, -((B-unit)//A)))
    return (plain(0, lo, first) + band(lo, mid, first, direction)
            + band(mid, hi, last, -direction) + plain(hi, n, last))
