"""Sum the booklet display counts over the three resource limits.

For x photo copies and up to m text copies, summing the choices of
the two closed copies and the remaining open spread gives

    6 * column = x*m*(m+1)*(3*P*(x-1) + 2*T*(m-1)).

P and T are the respective numbers of spreads. Both axes score zero.
All helpers return six times the count so only the final sum needs
division by six.
"""

from math import gcd


def _rectangle(x, y, photo, text):
    """Sum the column formula over 1..x at a constant height y."""
    return x*(x+1)*y*(y+1)*(photo*(x-1) + text*(y-1))


def _band(first, last, a, b, stock, photo, text, fourth):
    """Cover columns first..last under the single budget a*x+b*y <= stock."""
    n = last-first+1
    A, B = 3*photo, 2*text
    if n == 1:
        m = (stock-a*first)//b
        return first*m*(m+1)*(A*(first-1)+B*(m-1))

    g = gcd(a, b)
    step = b//g
    if step > 6:
        # Only binding can get here. Its slope is within 3/b of one,
        # so the first Euclidean reduction leaves a small denominator.
        # At x=first+i, the coefficients of m, m², m³ in the column
        # expression are A*x*(x-1)-B*x, A*x*(x-1), B*x.
        base, linear = A*first*(first-1), A*(2*first-1)
        weights = (0, 0, base-B*first, 0, linear-B, base,
                   0, A, linear, B*first, 0, 0, A, B, 0)
        return fourth(n, -a, stock-a*first, b, weights)

    # Along one residue class x increases by step and m drops by drop.
    # For a class of size k put t=2*j-(k-1) at index j. Then
    # 2*x=X+step*t and 2*m+1=Y-drop*t. Multiplying the column by 16
    # gives (X+step*t) * ((Y-drop*t)²-1) * (Z+slope*t).
    # Odd moments vanish. At most two class sizes need even moments.
    drop = a//g
    slope = A*step - B*drop
    quadratic = step*slope
    drop2 = drop*drop
    blocks, extra = divmod(n, step)
    total = 0
    for k, count in ((blocks+1, extra), (blocks, step-extra)):
        if not count or not k:
            continue
        if k == 1:
            # At most six singleton classes. Their higher moments vanish.
            for x in range(first, first+count):
                m = (stock-a*x)//b
                total += 240*x*m*(m+1)*(A*(x-1)+B*(m-1))
            break
        shift_x = step*(k-1)
        shift_y = 1-drop*(k-1)
        const = second = 0
        for x in range(first, first+count):
            X = 2*x + shift_x
            Y = 2*((stock-a*x)//b) + shift_y
            Z = A*(X-2) + B*(Y-3)
            xz, pair = X*Z, Y*Y-1
            const += xz*pair
            second += drop2*xz + quadratic*pair - 2*drop*Y*(X*slope + Z*step)
        first += count
        # With r=k²-1 the second and fourth moments of t are k*r/3
        # and k*r*(3*r-4)/15. Clear both denominators in one operation.
        r = k*k-1
        total += k*(15*const + r*(5*second + (3*r-4)*count*quadratic*drop2))
    return total//240


def solve(width, height, rules, c, cubic, fourth):
    if width < 2 or height < 2:
        return 0
    (pi, ti, ink), (ps, ts, sheets), (pt, tt, seconds) = rules
    P, T = c[7], c[8]
    y = height-1
    # All unit costs are positive. Keep room for one text copy.
    last = min(width-1, (ink-ti)//pi, (sheets-ts)//ps, (seconds-tt)//pt)
    if last <= 0:
        return 0
    if last == 1:
        m = min(y, (ink-pi)//ti, (sheets-ps)//ts, (seconds-pt)//tt)
        return T*m*(m+1)*(m-1)//3
    full = min(last, (ink-ti*y)//pi, (sheets-ts*y)//ps, (seconds-tt*y)//pt)
    if full == last:
        return _rectangle(last, y, P, T)//6

    # The application guarantees ps/ts < pt/tt < pi/ti. As x grows
    # the tightest real bound can only progress from paper to time to
    # ink. Taking the minimum before flooring preserves the integer cap.
    # Each cutoff includes an exact tie in the earlier interval.
    paper = (seconds*ts - sheets*tt)//(pt*ts - ps*tt)
    binding = (ink*tt - seconds*ti)//(pi*tt - pt*ti)
    if paper > binding:
        # Time does not win. Intersect the other two directly.
        paper = binding = (ink*ts - sheets*ti)//(pi*ts - ps*ti)

    x = min(last, paper)
    if x > 0 and x > full:
        # Transpose just the paper region. All columns through x reach
        # low. Above low, count photo copies for each text quantity,
        # exchanging the spread weights. This replaces periods up to
        # eleven by periods of at most five, with no prefix subtraction.
        low = (sheets-ps*x)//ts
        high = min(y, (sheets-ps)//ts)
        score = _rectangle(x, low, P, T)
        if low < high:
            score += _band(low+1, high, ts, ps, sheets, T, P, fourth)
    else:
        x = max(0, full)
        score = _rectangle(x, y, P, T) if x else 0
    stop = min(last, binding)
    if x < stop:
        score += _band(x+1, stop, pt, tt, seconds, P, T, fourth)
        x = stop
    if x < last:
        score += _band(x+1, last, pi, ti, ink, P, T, fourth)
    return score//6
