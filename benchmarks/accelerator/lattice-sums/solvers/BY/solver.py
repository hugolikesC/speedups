"""Clip two affine schedules to their overlap, then sum exactly.

Only the ambiguous interval needs both clocks. A short interval can be
read directly. Integer linear interpolation sometimes settles the whole
interval with a single pair of bounds. Otherwise a discrete primitive
combines the baseline and correction in two one-clock sums per sign.
"""

from math import gcd
from operator import sub


def _translate(c, start):
    """Replace x by start+x without changing the second coordinate."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s + start * (x + start * (xx + start * xxx)),
            x + start * (2 * xx + 3 * start * xxx),
            y + start * (xy + start * xxy), xx + 3 * start * xxx,
            xy + 2 * start * xxy, yy + start * xyy, xxx, xxy, xyy, yyy)


def _parallel(n, a, b, d, r, gap, yes, no, cubic):
    """Return a total if at most one exceptional residue class is needed."""
    # R = (a*x+b) % d. The low side R*r < gap takes 'no'. For a negative
    # gap the low side instead means equality, with threshold gap+d*r.
    if gap < 0:
        gap += d*r
        yes, no = no, yes
    g = gcd(a, d)
    period = d // g
    phase, first = divmod(b, g)
    # R visits first + g*j with j=(phase+(a//g)*x) mod period.
    count = -((first*r - gap) // (g*r))
    if count == 0 or count == period:
        return cubic(n, a, b, d, no if count else yes)
    if count == 1 and (period != 2 or any(no)):
        target = 0
    elif count == period - 1:
        target = -1
        yes, no = no, yes
    else:
        return None
    answer = cubic(n, a, b, d, yes) if any(yes) else 0
    step = a // g
    # The reduced step is coprime to the period, so this index is unique.
    start = (target - phase) % period
    if start and step != 1 and period != 2:
        start = start * pow(step, -1, period) % period
    if start >= n:
        return answer
    # On the exceptional progression x=start+period*k the floor is affine.
    c = tuple(map(sub, no, yes))
    if start:
        c = _translate(c, start)
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    t = period * period
    c = (s, x*period, y, xx*t, xy*period, yy, xxx*t*period, xxy*t, xyy*period, yyy)
    length = (n - 1 - start) // period + 1
    return answer + cubic(length, step, (a*start+b)//d, 1, c)


def _window(n, a, b, d, slope, offset, divisor, yes, no, cubic):
    """Equality is exactly 0 <= slope*x+offset < divisor on this interval."""
    if slope < 0:
        slope, offset = -slope, divisor - 1 - offset
    end = offset + slope * (n - 1)
    if offset >= divisor or end < 0:
        return cubic(n, a, b, d, no) if any(no) else 0
    if offset >= 0 and end < divisor:
        return cubic(n, a, b, d, yes) if any(yes) else 0
    # A constant comparison has returned already.
    first = 0 if offset >= 0 else -(offset // slope)
    stop = n if end < divisor else -((offset - divisor) // slope)
    answer = cubic(n, a, b, d, no) if any(no) else 0
    if first < stop:
        delta = tuple(map(sub, yes, no))
        answer += cubic(stop, a, b, d, delta)
        if first:
            answer -= cubic(first, a, b, d, delta)
    return answer


def _pair(n, a, b, d, p, q, r, upper, yes, no, cubic, fourth):
    """Collapse two adjacent levels into a discrete difference.

    When the first line is above the other, z is y or y-1. Start with
    yes and add (F(z)-F(y))/12, where F(t)-F(t-1)=12*(yes-no)(t).
    For the opposite order, z-1 is y-1 or y. Exchange the charges and
    use z-1. This identity is polynomial, including for negative levels.
    """
    if not upper:
        yes, no = no, yes
        q -= r
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = map(sub, yes, no)
    if not (x or y or xx or xy or yy or xxx or xxy or xyy or yyy):
        left = (yes[0], yes[1], yes[2]-s) + yes[3:]
        return cubic(n, a, b, d, left) + cubic(n, p, q, r, (0, 0, s) + (0,)*7)
    f2 = 12*s + 6*y + 2*yy
    f4 = 12*x + 6*xy + 2*xyy
    f5 = 6*y + 6*yy + 3*yyy
    f7, f8, f9 = 12*xx + 6*xxy, 6*(xy + xyy), 4*yy + 6*yyy
    right = (0, 0, f2, 0, f4, f5, 0, f7, f8, f9)
    # Distribute the default charge into the first sum.
    left = (12*yes[0], 12*yes[1], 12*yes[2]-f2, 12*yes[3],
            12*yes[4]-f4, 12*yes[5]-f5, 12*yes[6], 12*yes[7]-f7,
            12*yes[8]-f8, 12*yes[9]-f9)
    if not (xxx or xxy or xyy or yyy):
        return (cubic(n, a, b, d, left) + cubic(n, p, q, r, right)) // 12
    left += (0, -12*xxx, -6*xxy, -4*xyy, -3*yyy)
    right += (0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    return (fourth(n, a, b, d, left, cubic)
            + fourth(n, p, q, r, right, cubic)) // 12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Sum the selected polynomial at (x, floor(left(x))) in [0,n)."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    if yes == no:
        return cubic(n, a, b, d, yes) if any(yes) else 0
    # Complements reduce the six cases to <=, >= and ==.
    if rel in (">", "<", "!="):
        yes, no = no, yes
    if n == 1:
        y, z = b // d, q // r
        match = y <= z if rel in ("<=", ">") else y >= z if rel in (">=", "<") else y == z
        c = yes if match else no
        return c[0] + y * (c[2] + y * (c[5] + y * c[9]))
    slope = a*r - p*d
    offset = b*r - q*d
    scale = d*r
    if not slope and not offset:
        return cubic(n, a, b, d, yes) if any(yes) else 0

    # The open interval low < slope*x+offset < high is the only
    # region where the normalized test reduces to equality of floors.
    if rel in ("<=", ">"):
        low, high, before, after = 0, scale, yes, no
    elif rel in (">=", "<"):
        low, high, before, after = -scale, 0, no, yes
    else:
        low, high, before, after = -scale, scale, no, no
    reverse = slope < 0
    if reverse:
        slope, offset = -slope, -offset
        low, high, before, after = -high, -low, after, before
    end = slope * (n - 1) + offset
    if end <= low:
        return cubic(n, a, b, d, before) if any(before) else 0
    if offset >= high:
        return cubic(n, a, b, d, after) if any(after) else 0
    if not slope and n > 6:
        quick = _parallel(n, a, b, d, r, offset, yes, no, cubic)
        if quick is not None:
            return quick
    start = 0 if offset > low else (low - offset) // slope + 1
    stop = n if end < high else -((offset - high) // slope)

    # Rebase each piece on its own origin to avoid evaluating two long
    # prefixes for a short interval far from the start of the job.
    answer = 0
    if start and any(before):
        answer = cubic(start, a, b, d, before)
    if stop < n and any(after):
        answer += cubic(n - stop, a, a*stop+b, d, _translate(after, stop))
    width = stop - start
    if width <= 6:
        for x in range(start, stop):
            y = (a*x+b) // d
            c = yes if y == (p*x+q) // r else no
            answer += (c[0] + x*(c[1] + x*(c[3] + x*c[6]))
                       + y*(c[2] + x*(c[4] + x*c[7])
                            + y*(c[5] + x*c[8] + y*c[9])))
        return answer
    if start:
        b += a * start
        q += p * start
        offset += slope * start
        yes, no = _translate(yes, start), _translate(no, start)

    # An integer secant through the first and last rounded values is
    # exact at every intervening integer. The unrounded line minus that
    # secant lies in [0,1) at both ends, hence throughout by linearity.
    # Subtracting the secant from the other line leaves a single window.
    last = width - 1
    y0 = b // d
    step, rem = divmod((a*last+b)//d - y0, last)
    if not rem:
        return answer + _window(width, step, y0, 1, p-step*r, q-y0*r,
                                r, yes, no, cubic)
    z0 = q // r
    step, rem = divmod((p*last+q)//r - z0, last)
    if not rem:
        return answer + _window(width, a, b, d, a-step*d, b-z0*d,
                                d, yes, no, cubic)

    # Only equality can need both orders. At an exact tie either formula
    # works. There are at most two paired sums regardless of period.
    if offset < 0 < offset + slope * last:
        split = -(offset // slope)
        answer += _pair(split, a, b, d, p, q, r, reverse, yes, no, cubic, fourth)
        return answer + _pair(width-split, a, b+a*split, d, p, q+p*split, r,
                              not reverse, _translate(yes, split), _translate(no, split),
                              cubic, fourth)
    upper = reverse if offset < 0 else not reverse
    return answer + _pair(width, a, b, d, p, q, r, upper, yes, no, cubic, fourth)
