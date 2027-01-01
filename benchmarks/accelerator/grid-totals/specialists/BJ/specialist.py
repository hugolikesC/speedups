"""Marker previews on a map with four triangular corner labels.

Use the generator's fixed corner order and half-cell thresholds.
On a nonempty map, each leg is at most half its dimension rounded up.
The absolute rule coefficients give both legs and determine the threshold.
Start with all previews and subtract the excluded corners.

Turn the grid so width <= height. Top and bottom labels cannot
overlap. The only possible shared row would be the central one on an
odd-height map, with rise = ceil(height/2). On it the excluded cells
would need horizontal distance from the corner strictly below
run/(2*rise) <= 1/2, impossible for a cell center. In a top or bottom
pair only the central column can be shared. Both runs then coincide,
so the larger rise excludes a superset there. Give it that column.

Each corner needs at most one quartic floor sum. All remaining work
uses a fixed number of arithmetic operations and optional gcd reductions.
"""

from math import gcd


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    (ex, ey, _), (qx, qy, _), (sx, sy, _), (fx, fy, _) = rules
    hold, across, up = c[0], c[7], c[8]
    # Each pair is left rise, left run, right rise, right run.
    if width > height:
        width, height = height, width
        across, up = up, across
        top = -ey, -ex, sy, -sx
        bottom = -qy, qx, fy, fx
    else:
        top = -ex, -ey, qx, -qy
        bottom = -sx, sy, fx, fy

    if width <= 2:
        # Every run is one cell. Each corner excludes floor(rise/2)
        # entries from its own column.
        first, stop = top[0]//2, height-bottom[0]//2
        if width == 1:
            first = max(first, top[2]//2)
            stop = min(stop, height-bottom[2]//2)
        value = (stop*(stop+1)*(3*hold + 2*up*(stop-1))
                 - first*(first+1)*(3*hold + 2*up*(first-1)))
        if width == 2:
            first, stop = top[2]//2, height-bottom[2]//2
            frames = 3*(hold+across)
            value += 2*(stop*(stop+1)*(frames + 2*up*(stop-1))
                        - first*(first+1)*(frames + 2*up*(first-1)))
        return value // 6

    # Keep six times the paint count throughout. For all starts, the
    # average x weighted by x+1 is 2*(width-1)/3, and likewise for y.
    total = (width*(width+1)*height*(height+1) // 2
             * (3*hold + 2*(across*(width-1) + up*(height-1))))

    # Write X=x+1, Y=y+1. Each cell costs X*Y*(hold-across-up +
    # across*X + up*Y). Sum over t excluded cells in a column, with Y
    # ranging from 1 to t at the top or height down to height-t+1
    # at the bottom. The scaled sum is
    # X*t*(J + K*X + t*(L + M*X + N*t)).
    base, step, N = 3*(hold-across-up), 3*across, 2*up
    z = 2*height+1
    for pair, J, K, L, M in (
        (top, base+up, step, base+3*up, step),
        (bottom, z*base + (6*height*(height+1)+1)*up,
         z*step, -base-3*z*up, -step),
    ):
        a, b, e, f = pair
        left, right = b, f
        if b + f > width:
            if a < e:
                left -= 1
            else:
                right -= 1

        # Identical disjoint triangles share their floor sequence.
        # Combine X_left + X_right and X_left² + X_right² before summing.
        if a == e and b == f and left == right and b > 2:
            p, q = b, width+1-b
            s, r, d = width+1, p*p+q*q, 2*(q-p)
            weights = (0, 0, J*s+K*r, 0, K*d, L*s+M*r,
                       0, 2*K, M*d, N*s, 0, 0, 2*M, 0, 0)
            total -= fourth(b, a, (a+b-1)//2, b, weights)
            continue

        for rise, run, n, p, sign in ((a, b, left, left, -1),
                                       (e, f, right, width+1-right, 1)):
            # Walk outwards from the inner end, X = p + sign*i.
            # The count t is the number of j >= 0 satisfying
            # run*(2*j+1) < rise*(2*(i+run-n)+1).
            # The -1 in the numerator preserves starts on the diagonal.
            skip = run-n
            # Reduce the inequality before rounding. Its comparison
            # stays strict and n stays in original cell units.
            if run > 1 << 30:
                factor = gcd(rise, run)
                if factor > 1:
                    rise //= factor
                    run //= factor
            offset = (rise+run-1)//2 + skip*rise
            if n <= 3:
                t = offset//run
                total -= p*t*(J+K*p + t*(L+M*p+N*t))
                if n >= 2:
                    p += sign
                    t = (rise+offset)//run
                    total -= p*t*(J+K*p + t*(L+M*p+N*t))
                if n == 3:
                    p += sign
                    t = (2*rise+offset)//run
                    total -= p*t*(J+K*p + t*(L+M*p+N*t))
                continue
            k, m = K*p, M*p
            weights = (0, 0, p*(J+k), 0, sign*(J+2*k), p*(L+m),
                       0, K, sign*(L+2*m), N*p, 0, 0, M, sign*N, 0)
            total -= fourth(n, rise, offset, run, weights)
    return total // 6
