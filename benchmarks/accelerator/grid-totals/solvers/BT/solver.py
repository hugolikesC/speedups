"""Exact sums of cubic charges on a grid clipped by linear inequalities.

Build two minima U and V, bounding y above by U and -y above by V.
Where U+V >= 0, the integer column runs from -floor(V) up to floor(U).
It may be empty, but the exclusive end is never below its start. Where
U+V < 0 we must discard the column before subtracting the two prefixes.

The feasible real projection is one interval. Find it once, then sum each
boundary separately so a breakpoint on one side never splits the callback
on the other. For m rules the geometry costs O(m log m) time and O(m)
space. Each surviving sloping segment needs at most one quartic sum.
"""


def _chain(lines, cap, lo, hi):
    """Minimum including a flat cap, as (first integer x, a, b, d) runs."""
    flat = (lo, 0, cap, 1)
    if not lines:
        return [flat]
    if len(lines) == 1:
        # One sloping edge. The smaller slope wins at an exact tie.
        a, b, d = lines[0]
        cut = -((b - d * cap) // a)
        edge = (lo, a, b, d)
        if a > 0:
            if cut <= lo:
                return [flat]
            return [edge] if cut > hi else [edge, (cut, 0, cap, 1)]
        if cut <= lo:
            return [edge]
        return [flat] if cut > hi else [flat, (cut, a, b, d)]

    # Distinct slopes differ by at least 1/10**30, strictly above 2**-100.
    # The integer sort key therefore orders them exactly, even near ties.
    lines.append((0, cap, 1))
    lines.sort(key=lambda line: (line[0] << 100) // line[2], reverse=True)
    hull = []
    for a, b, d in lines:
        while hull:
            start, p, q, r = hull[-1]
            slope = p * d - a * r
            delta = q * d - b * r
            if slope:
                # New edge wins when slope*x + delta >= 0.
                cut = -(delta // slope)
                if cut > start:
                    if cut <= hi:
                        hull.append((cut, a, b, d))
                    break
            elif delta <= 0:
                break
            hull.pop()
        else:
            hull.append((lo, a, b, d))
    return hull


def _moments(start, end):
    """Power sums through degree three over [start,end)."""
    v = end * (end - 1) // 2
    u = start * (start - 1) // 2
    s = (v * (2 * end - 1) - u * (2 * start - 1)) // 3
    return end - start, v - u, s, (v - u) * (v + u)


def _prefix(start, end, a, b, d, weights, fourth):
    """Sum the scaled primitive at floor((a*x+b)/d), start <= x < end."""
    n = end - start
    b += a * start
    t = b // d
    if not a or (b + a * (n - 1)) // d == t:
        # A constant integer limit needs only ordinary power sums.
        if not t:
            return 0
        _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
        _, first, second, third = _moments(start, end)
        return t * (n * (A + t * (E + t * (H + t * J)))
                    + first * (B + t * (F + t * I))
                    + second * (C + t * G) + third * D)
    if start:
        # Translate all x powers once instead of evaluating two prefixes.
        _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
        x = start
        weights = (0, 0, A + x * (B + x * (C + x * D)),
                   0, B + x * (2 * C + 3 * x * D), E + x * (F + x * G),
                   0, C + 3 * x * D, F + 2 * x * G, H + x * I,
                   0, D, G, I, J)
    return fourth(n, a, b, d, weights)


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo = bottom = 0
    hi = width - 1
    top = height - 1
    upper, lower = [], []
    for u, v, w in rules:
        if not v:
            if u > 0:
                hi = min(hi, w // u)
            elif u < 0:
                lo = max(lo, -(w // -u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w // v)
            else:
                bottom = max(bottom, -(w // -v))
        elif v > 0:
            if w < v * top + (u * hi if u > 0 else u * lo):
                upper.append((-u, w, v))
        elif w < v * bottom + (u * hi if u > 0 else u * lo):
            lower.append((-u, w, -v))
    if lo > hi or bottom > top:
        return 0

    # A pinned coordinate leaves only scalar inequalities. In that case,
    # or when all edges are axial, avoid both hulls and all quartic setup.
    k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if lo == hi or top == bottom or not (upper or lower):
        if lo == hi:
            for a, b, d in upper:
                top = min(top, (a * lo + b) // d)
            for a, b, d in lower:
                bottom = max(bottom, -((a * lo + b) // d))
        elif top == bottom:
            for lines, cap in ((upper, top), (lower, -bottom)):
                for a, b, d in lines:
                    delta = b - cap * d
                    if a > 0:
                        lo = max(lo, -(delta // a))
                    else:
                        hi = min(hi, delta // -a)
        if lo > hi or bottom > top:
            return 0
        nx, sx, qx, rx = _moments(lo, hi + 1)
        ny, sy, qy, ry = _moments(bottom, top + 1)
        return (ny * (nx * k + sx * x + qx * xx + rx * xxx)
                + sy * (nx * y + sx * xy + qx * xxy)
                + qy * (nx * yy + sx * xyy) + ry * nx * yyy)

    up = _chain(upper, top, lo, hi)
    down = _chain(lower, -bottom, lo, hi)

    # Each active pair must have nonnegative sum everywhere in the
    # projection, even off its own run. Applying these necessary bounds
    # is sufficient since every x has a pair attaining the two minima.
    i, j = len(up) - 1, len(down) - 1
    while True:
        left, a, b, d = up[i]
        right, p, q, r = down[j]
        slope = a * r + p * d
        intercept = b * r + q * d
        if slope > 0:
            lo = max(lo, -(intercept // slope))
        elif slope < 0:
            hi = min(hi, intercept // -slope)
        elif intercept < 0:
            return 0
        if lo > hi:
            return 0
        if left <= lo and right <= lo:
            break
        if left >= right:
            i -= 1
        if right >= left:
            j -= 1

    # 12 times the sum of the charge at y=0,...,t-1. The factors for
    # y, y² and y³ are 6t(t-1), 2t(t-1)(2t-1) and 3t²(t-1)².
    weights = (0, 0, 12*k - 6*y + 2*yy,
               0, 12*x - 6*xy + 2*xyy, 6*y - 6*yy + 3*yyy,
               0, 12*xx - 6*xxy, 6*xy - 6*xyy, 4*yy - 6*yyy,
               0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    answer = 0
    for chain, positive in ((up, True), (down, False)):
        end = hi + 1
        for first, a, b, d in reversed(chain):
            if first >= end:
                continue
            start = max(first, lo)
            if positive:
                answer += _prefix(start, end, a, b + d, d, weights, fourth)
            elif a or b:
                # -floor(V) = floor((-numerator + d - 1)/d).
                answer -= _prefix(start, end, -a, d - 1 - b, d, weights, fourth)
            if start == lo:
                break
            end = start
    return answer // 12
