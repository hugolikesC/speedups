"""Sum a cubic between two concave envelopes on an integer grid.

Keep the minimum upper bound U on y and the minimum upper bound V on
-y. The projection U+V >= 0 is an interval. Intersect the corresponding
linear inequalities first, then sum the two boundaries independently.
Each surviving edge needs at most one call to the supplied floor sum.
"""

from math import gcd


def _chain(lines, cap, first, last):
    """Build the lower envelope in order of decreasing rational slope."""
    if not lines:
        return [(first, 0, cap, 1)]
    lines.append((0, 0, cap, 1))
    lines.sort()
    chain = []
    for _, a, b, d in lines:
        while chain:
            start, p, q, r = chain[-1]
            # The new line wins for step*x >= gap, with step >= 0.
            step = p*d - a*r
            gap = b*r - q*d
            if step*last < gap:
                break
            if step*start >= gap:
                chain.pop()
                continue
            # Parallel lines have already been resolved by the two tests.
            chain.append((-((-gap) // step), a, b, d))
            break
        else:
            chain.append((first, a, b, d))
    return chain


def _moments(lo, hi):
    """Sums of x^0 through x^3 on the inclusive interval."""
    n = hi - lo + 1
    center = hi + lo
    one = n * center // 2
    spread = n*n - 1
    square = center*center
    return n, one, n * (3*square + spread) // 12, one * (square + spread) // 4


def _rectangle(first, last, bottom, top, c):
    n, x, xx, xxx = _moments(first, last)
    m, y, yy, yyy = _moments(bottom, top)
    return (n*(m*c[0] + y*c[2] + yy*c[5] + yyy*c[9])
            + x*(m*c[1] + y*c[4] + yy*c[8])
            + xx*(m*c[3] + y*c[7]) + xxx*m*c[6])


def _line(first, last, a, b, d, c):
    """Opposing constraints force d*y=a*x+b on the entire projection."""
    g = gcd(a, d)
    if b % g:
        return 0
    step, rise = d // g, a // g
    if step > 1:
        # The reduced slope is coprime to step. Find the first admissible x.
        first += (-((a*first+b)//g) * pow(rise, -1, step)) % step
        if first > last:
            return 0
    n = (last-first) // step + 1
    # Twice the coordinates along this progression are X+step*t, Y+rise*t
    # with t = 1-n, 3-n, ..., n-1. Odd powers cancel and mean(t^2) is
    # (n^2-1)/3. Multiply the average cubic by 24 to keep it integral.
    X = 2*first + (n-1)*step
    Y = 2*((a*first+b)//d) + (n-1)*rise
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    base = (24*s + 12*(x*X + y*Y) + 6*(xx*X*X + xy*X*Y + yy*Y*Y)
            + 3*(X*X*(xxx*X + xxy*Y) + Y*Y*(xyy*X + yyy*Y)))
    even = (step*step*(2*xx + 3*xxx*X + xxy*Y)
            + 2*step*rise*(xy + xxy*X + xyy*Y)
            + rise*rise*(2*yy + xyy*X + 3*yyy*Y))
    return n * (base + (n*n-1)*even) // 24


def _sum_edges(chain, first, last, lower, weights, fourth):
    """Integrate the primitive at a sequence of exclusive heights."""
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    answer = 0
    for start, a, b, d in reversed(chain):
        if start > last:
            continue
        if start < first:
            start = first
        # Use height floor(U)+1 above and -floor(V) below.
        if lower:
            a, b = -a, d-1-b
        else:
            b += d
        n = last - start + 1
        intercept = a*start + b
        y = intercept // d
        # If the two endpoint heights admit an integer affine interpolant,
        # the true line minus it lies in [0,1) at both ends. It does so
        # everywhere between them as well, so all floors agree with it.
        if not a or n == 1:
            u = rem = 0
        elif d == 1:
            u, rem = a, 0
        else:
            u, rem = divmod((a*last+b)//d - y, n-1)
        if rem:
            # Translate x to start+x. Only six coefficients can change.
            w = weights
            if start:
                w = (0, 0, A + start*(B + start*(C + start*D)), 0,
                     B + start*(2*C + 3*start*D), E + start*(F + start*G), 0,
                     C + 3*start*D, F + 2*start*G, H + start*I, 0, D, G, I, J)
            answer += fourth(n, a, intercept, d, w)
        elif u:
            # Substitute t=u*x+v into the primitive, keeping t factored.
            # For each coefficient of x^k in the cubic factor the required
            # moment is v*sum(x^k)+u*sum(x^(k+1)).
            v = y - start*u
            g, h = H + v*J, I + u*J
            e, f, k = E + v*g, F + u*g + v*h, G + u*h
            _, x, xx, xxx = _moments(start, last)
            center2 = (last+start)**2
            spread = n*n-1
            xxxx = n*(15*center2*(center2 + 2*spread) + spread*(3*spread-4)) // 240
            answer += ((A + v*e)*(v*n + u*x) + (B + v*f + u*e)*(v*x + u*xx)
                       + (C + v*k + u*f)*(v*xx + u*xxx) + (D + u*k)*(v*xxx + u*xxxx))
        elif y:
            _, x, xx, xxx = _moments(start, last)
            answer += y*(n*(A + y*(E + y*(H + y*J))) + x*(B + y*(F + y*I))
                         + xx*(C + y*G) + xxx*D)
        if start == first:
            break
        last = start - 1
    return answer


def solve(width, height, rules, c, fourth):
    """Return the exact total over all lattice points obeying every rule."""
    if not width or not height or not any(c):
        return 0
    first, last = 0, width - 1
    bottom, top = 0, height - 1
    upper, lower = [], []
    for u, v, w in rules:
        if not v or height == 1:
            if u > 0:
                last = min(last, w // u)
            elif u < 0:
                first = max(first, -(w // -u))
            elif w < 0:
                return 0
        elif not u or width == 1:
            if v > 0:
                top = min(top, w // v)
            else:
                bottom = max(bottom, -(w // -v))
        else:
            # A box from the origin to the current upper limits contains
            # every candidate. Check its farthest or nearest corner before
            # spending a division and a sort entry on this constraint.
            if w >= 0:
                if (u*last if u > 0 else 0) + (v*top if v > 0 else 0) <= w:
                    continue
            elif (u*last if u < 0 else 0) + (v*top if v < 0 else 0) > w:
                return 0
            # Both envelopes minimize (w-u*x)/abs(v). Sort by the
            # negative slope. Different rational slopes differ by at
            # least 1/10^30, so scaling by 2^100 gives exact ordering.
            d = abs(v)
            line = ((u << 100) // d, -u, w, d)
            if v > 0:
                upper.append(line)
            else:
                lower.append(line)
    if first > last or bottom > top:
        return 0
    if not upper and not lower:
        return _rectangle(first, last, bottom, top, c)

    upper = _chain(upper, top, first, last)
    lower = _chain(lower, -bottom, first, last)
    if len(upper) == len(lower) == 1 and not (upper[0][1] or lower[0][1]):
        return _rectangle(first, last, bottom, top, c)
    # Merge the chains from the right. Every encountered pair must sum
    # to a nonnegative number at every feasible x, even outside the run
    # where that pair is active. Conversely, each x has its active pair
    # checked here. These clips give the entire projected interval.
    i, j = len(upper)-1, len(lower)-1
    pinned = None
    while i >= 0 and j >= 0:
        s, a, b, d = upper[i]
        t, p, q, r = lower[j]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope > 0:
            first = max(first, -(offset // slope))
        elif slope < 0:
            last = min(last, offset // -slope)
        elif offset < 0:
            return 0
        elif offset == 0:
            pinned = a, b, d
        if first > last:
            return 0
        if s >= t:
            i -= 1
        if t >= s:
            j -= 1
    if pinned:
        return _line(first, last, *pinned, c)

    # P(x,t) = 12 times the sum of the input cubic for 0 <= y < t.
    # For U+V >= 0, -floor(V) <= floor(U)+1. If a thin real interval
    # contains no integer, the two heights coincide and cancel exactly.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    w = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
         0, 12*xx-6*xxy, 6*(xy-xyy), 4*yy-6*yyy, 0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    total = _sum_edges(upper, first, last, False, w, fourth)
    if len(lower) != 1 or lower[0][1] or lower[0][2]:
        total -= _sum_edges(lower, first, last, True, w, fourth)
    return total // 12
