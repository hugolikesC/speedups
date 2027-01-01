"""Sum a cubic over integer grid points cut out by closed half-planes.

Two lower envelopes bound y from above and -y from above. Their real
sum is concave. Clip the x projection using just its two ends, then
integrate the chains separately. A corner on one chain never splits
the work on the other. With m rules there are O(m log m) setup operations
and at most m + 2 floor sums, regardless of the grid dimensions.
"""

from math import gcd


def _chain(lines, cap, left, right):
    """Return (first integer x, slope numerator, offset, divisor) pieces."""
    if not lines:
        return [(left, 0, cap, 1)]
    lines.append((0, cap, 1))
    if len(lines) == 2:
        if lines[0][0] < 0:
            lines.reverse()
    else:
        # Unequal slopes differ by at least 1/10**30 > 2**-100.
        lines.sort(key=lambda p: (p[0] << 100) // p[2], reverse=True)
    stack = []
    for a, b, d in lines:
        while stack:
            start, p, q, r = stack[-1]
            delta = p*d - a*r
            gap = q*d - b*r
            if not delta:
                if gap <= 0:
                    break
            else:
                # The new line wins ties and is smaller to the right.
                cut = -(gap // delta)
                if cut > start:
                    if cut <= right:
                        stack.append((cut, a, b, d))
                    break
            stack.pop()
        else:
            stack.append((left, a, b, d))
    return stack


def _moments(lo, hi):
    """Sums of 1, x, x² and x³ on an inclusive interval."""
    n = hi - lo + 1
    s = n*(lo + hi)//2
    p = lo*hi
    return n, s, n*(6*p + (n-1)*(2*n-1))//6, s*(p + n*(n-1)//2)


def solve(width, height, rules, c, fourth):
    """Sum the ten cubic terms inside all rules, using exact integer arithmetic."""
    if not width or not height or not any(c):
        return 0
    left, right = 0, width - 1
    low, high = 0, height - 1
    top, bottom = [], []
    for u, v, w in rules:
        if not v or height == 1:
            if u > 0:
                right = min(right, w // u)
            elif u < 0:
                left = max(left, -(w // -u))
            elif w < 0:
                return 0
        elif not u or width == 1:
            if v > 0:
                high = min(high, w // v)
            else:
                low = max(low, -(w // -v))
        else:
            # Use one corner test on the current box. A rule accepting
            # the origin may be redundant. A rule rejecting it may be fatal.
            if w >= 0:
                if w >= u*(right if u > 0 else left) + v*(high if v > 0 else low):
                    continue
            elif w < u*(left if u > 0 else right) + v*(low if v > 0 else high):
                return 0
            # Integer left sides are multiples of g. Tightening removes
            # impossible narrow strips even before rounding the edges.
            g = gcd(u, v)
            if g != 1:
                u, v, w = u // g, v // g, w // g
            if v > 0:
                top.append((-u, w, v))
            else:
                bottom.append((-u, w, -v))
    if left > right or low > high:
        return 0

    r, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if not top and not bottom:
        n, s, t, p = _moments(left, right)
        m, h, k, q = _moments(low, high)
        return (m*(n*r + s*x + t*xx + p*xxx) + h*(n*y + s*xy + t*xxy)
                + k*(n*yy + s*xyy) + q*n*yyy)

    top = _chain(top, high, left, right)
    bottom = _chain(bottom, -low, left, right)

    # Any pair of lines requires slope*x + offset >= 0. If this clips
    # the endpoint beyond a corner, jump to the new active pair. At a
    # feasible endpoint, all other pairs have at least this much slack.
    i = j = 0
    last_i, last_j = len(top) - 1, len(bottom) - 1
    backwards = False
    while True:
        _, a, b, d = top[i]
        _, e, f, g = bottom[j]
        slope, offset = a*g + e*d, b*g + f*d
        if slope > 0:
            left = max(left, -(offset // slope))
        elif slope < 0:
            right = min(right, offset // -slope)
        elif offset < 0:
            return 0
        if left > right:
            return 0
        if backwards:
            if top[i][0] <= right and bottom[j][0] <= right:
                break
            while top[i][0] > right:
                i -= 1
            while bottom[j][0] > right:
                j -= 1
        else:
            if i == last_i and j == last_j:
                break
            if ((i == last_i or top[i+1][0] > left) and
                    (j == last_j or bottom[j+1][0] > left)):
                i, j = last_i, last_j
                backwards = True
                continue
            while i < last_i and top[i+1][0] <= left:
                i += 1
            while j < last_j and bottom[j+1][0] <= left:
                j += 1

    # P(x,t) is 12 times the sum for 0 <= y < t. In this projection
    # floor(top)+1 >= -floor(bottom), with equality for empty columns.
    # P = t*(A+Bx+Cx²+Dx³ + t*(E+Fx+Gx² + t*(H+Ix+Jt))).
    A, B = 12*r - 6*y + 2*yy, 12*x - 6*xy + 2*xyy
    C, D = 12*xx - 6*xxy, 12*xxx
    E, F, G = 6*(y-yy) + 3*yyy, 6*(xy-xyy), 6*xxy
    H, I, J = 4*yy - 6*yyy, 4*xyy, 3*yyy
    total = 0
    for sign, chain in ((1, top), (-1, bottom)):
        end = right + 1
        for start, a, b, d in reversed(chain):
            if start >= end:
                continue
            if start < left:
                start = left
            n = end - start
            if sign > 0:
                b += d
            else:
                a, b = -a, d - 1 - b
            b += a*start
            # A constant floor over a piece needs only power sums.
            if not a or n == 1 or (abs(a) < d and b//d == (b + a*(n-1))//d):
                z = b // d
                if z:
                    _, s, t, p = _moments(start, end-1)
                    total += sign*z*(n*(A + z*(E + z*(H + z*J)))
                                     + s*(B + z*(F + z*I)) + t*(C + z*G) + p*D)
            else:
                # Shift x to the start. One floor sum replaces two prefix
                # calls, and even a short piece far from zero stays short.
                if start:
                    a0 = A + start*(B + start*(C + start*D))
                    a1 = B + start*(2*C + 3*start*D)
                    a2 = C + 3*start*D
                    b0, b1 = E + start*(F + start*G), F + 2*start*G
                    h0 = H + start*I
                else:
                    a0, a1, a2, b0, b1, h0 = A, B, C, E, F, H
                weights = (0, 0, a0, 0, a1, b0, 0, a2, b1, h0, 0, D, G, I, J)
                total += sign * fourth(n, a, b, d, weights)
            if start == left:
                break
            end = start
    return total // 12
