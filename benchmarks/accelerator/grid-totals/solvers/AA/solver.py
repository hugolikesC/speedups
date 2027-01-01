"""Cubic lattice sums by exact discrete envelopes and endpoint clipping.

For R rules the geometry uses O(R log R) operations and O(R) storage.
Each nonhorizontal boundary contributes at most one floor sum.
"""
from bisect import bisect_left
from math import gcd


def _box(x0, x1, y0, y1, c):
    """Independent moments on an inclusive rectangle."""
    nx, ny = x1-x0+1, y1-y0+1
    if not any(c[1:]):
        return nx*ny*c[0]
    s, t = x0+x1, y0+y1
    xx, yy = nx*nx-1, ny*ny-1
    x, y = nx*s//2, ny*t//2
    x2, y2 = nx*(3*s*s+xx)//12, ny*(3*t*t+yy)//12
    x3, y3 = x*(s*s+xx)//4, y*(t*t+yy)//4
    return (nx*(ny*c[0]+y*c[2]+y2*c[5]+y3*c[9]) + x*(ny*c[1]+y*c[4]+y2*c[8])
            + x2*(ny*c[3]+y*c[7]) + x3*ny*c[6])


def _chain(lines, cap, lo, hi):
    """Minimize (a*x+b)/d at integer x. Store each piece with its start."""
    if not lines:
        return [(lo, 0, cap, 1)]
    lines.append((0, cap, 1))
    if len(lines) == 2:
        if lines[0][0] < 0:
            lines.reverse()
    else:
        # Distinct slopes differ by >= 1/10^30, greater than 2^-100.
        # This integer key thus sorts them exactly without fractions.
        lines.sort(key=lambda e: (e[0] << 100)//e[2], reverse=True)
    pieces = []
    for a, b, d in lines:
        start = lo
        while pieces:
            left, p, q, r = pieces[-1]
            # New edge takes over when slope*x >= diff, slope >= 0.
            slope, diff = p*d-a*r, b*r-q*d
            if diff <= slope*left:
                pieces.pop()
                continue
            if diff >= slope*hi:      # A tie only at hi needs no new piece.
                start = hi+1
            else:
                start = -((-diff)//slope)
            break
        if start <= hi:
            pieces.append((start, a, b, d))
    return pieces


def _parallel(lo, hi, a, b, d, q, r, c, fourth):
    """Partition -q <= d*y-a*x <= b into groups of d levels, one y each."""
    scale = gcd(a, d)
    a, b, d = a//scale, b//scale, d//scale
    q = q//(r//d)  # Both slopes have reduced denominator d.
    if b < -q:
        return 0
    rows, extra = divmod(b+q+1, d)
    if extra+extra > d:
        rows, extra = rows+1, extra-d
    if abs(extra) > 2:
        return None
    s, p, t, u, v, w, f, g, h, j = c
    # Each leftover level is one progression. Correct either an
    # undershoot or an overshoot below the last complete group.
    inv = pow(a, -1, d) if extra else 0
    ans = 0
    for level in range(min(0, extra)-q, max(0, extra)-q):
        x = lo+(-level*inv-lo) % d
        if x > hi:
            continue
        y = (a*x+level)//d
        n = (hi-x)//d+1
        # The progression has step (d,a). Centering cancels odd powers.
        # X,Y are twice its midpoint. The index variance is (n²-1)/12.
        X, Y = 2*x+(n-1)*d, 2*y+(n-1)*a
        mid = 8*s+X*(4*p+X*(2*u+X*f))+Y*(4*t+X*(2*v+X*g)+Y*(2*w+X*h+Y*j))
        curve = d*d*(2*u+3*f*X+g*Y)+2*d*a*(v+g*X+h*Y)+a*a*(2*w+h*X+3*j*Y)
        ans += n*(3*mid+(n*n-1)*curve)
    ans = (-ans if extra < 0 else ans)//24
    if not rows:
        return ans
    # The complete groups give consecutive rows ending at floor((a*x+b)/d).
    # Sum the cubic at shifts 0,-1,...,1-rows of that floor.
    if lo:
        s, p, t = s+lo*(p+lo*(u+lo*f)), p+lo*(2*u+3*lo*f), t+lo*(v+lo*g)
        u, v, w = u+3*lo*f, v+2*lo*g, w+lo*h
    z = rows*(1-rows)//2
    z2 = -z*(2*rows-1)//3
    weights = (rows*s+z*t+z2*w-z*z*j, rows*p+z*v+z2*h, rows*t+2*z*w+3*z2*j,
               rows*u+z*g, rows*v+2*z*h, rows*w+3*z*j, rows*f, rows*g, rows*h,
               rows*j, 0, 0, 0, 0, 0)
    return ans+fourth(hi-lo+1, a, b+a*lo, d, weights)


def solve(width, height, rules, c, fourth):
    """Sum c over the grid subject to all u*x+v*y <= w."""
    if not width or not height or not any(c):
        return 0
    if not rules:
        return _box(0, width-1, 0, height-1, c)
    lo = bottom = 0
    hi, top = width-1, height-1
    slants = []
    for rule in rules:
        u, v, w = rule
        if u and v:
            slants.append(rule)
        elif u > 0:
            hi = min(hi, w//u)
        elif u < 0:
            lo = max(lo, -(w//-u))
        elif v > 0:
            top = min(top, w//v)
        elif v < 0:
            bottom = max(bottom, -(w//-v))
        elif w < 0:
            return 0
    if lo > hi or bottom > top:
        return 0
    # Clip against the best possible y, and omit rules whose worst
    # corner passes. Later cuts only shrink this enclosing rectangle.
    up, down = [], []
    for u, v, w in slants:
        if v > 0:
            near, far, side = bottom, top, up
        else:
            near, far, side = top, bottom, down
        room = w-u*(hi if u > 0 else lo)
        if room >= v*far:
            continue
        if room < v*near:
            if u > 0:
                hi = (w-v*near)//u
            else:
                lo = -((w-v*near)//-u)
            if lo > hi:
                return 0
        if bottom != top:
            side.append((-u, w, abs(v)))
    if lo == hi or not (up or down):
        for a, b, d in up:
            top = min(top, (a*lo+b)//d)
        for a, b, d in down:
            bottom = max(bottom, -((a*lo+b)//d))
        return _box(lo, hi, bottom, top, c) if bottom <= top else 0

    # U bounds y above. V bounds -y above. The real projection in x
    # is exactly the intersection of U+V >= 0 for every pair of lines.
    upper = _chain(up, top, lo, hi)
    lower = _chain(down, -bottom, lo, hi)
    if up and down:
        # Clip only a failing endpoint, using the pair active there.
        # Its affine inequality then holds everywhere still under
        # consideration. Each further failure requires a new edge.
        # Once both endpoints pass, so does the interior.
        for direction, i in ((1, 0), (-1, -1)):
            x = lo if direction == 1 else hi
            U, V = upper[i], lower[i]
            while True:
                _, a, b, d = U
                _, p, q, r = V
                slope, offset = a*r+p*d, b*r+q*d
                if slope*x+offset >= 0:
                    break
                if direction*slope <= 0:
                    return 0
                if direction == 1:
                    x = lo = -(offset//slope)
                else:
                    x = hi = offset//-slope
                if lo > hi:
                    return 0
                U = upper[bisect_left(upper, (x+1,))-1]
                V = lower[bisect_left(lower, (x+1,))-1]
            if direction == 1:
                first_u, first_v = U, V
        if not slope and U is first_u and V is first_v:
            answer = _parallel(lo, hi, a, b, d, q, r, c, fourth)
            if answer is not None:
                return answer

    # For U+V >= 0 the integer interval [-floor(V), floor(U)] is
    # nonempty or has endpoints exactly one apart in reverse order.
    # Hence F(floor(U)+1)-F(-floor(V)) works even for empty columns,
    # where F(t) = 12 * sum_{0 <= y < t} c(x,y).
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    A, B, C = 12*s-6*y+2*yy, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy
    D, E, F = 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy
    G31, G22, G13, G04 = 12*xxx, 6*xxy, 4*xyy, 3*yyy
    weights = (0, 0, A, 0, B, C, 0, D, E, F, 0, G31, G22, G13, G04)
    answer = 0
    # Sum each side independently. A switch on the other side never
    # splits this sum. Translating x needs only one callback per slant.
    for sign, chain in ((1, upper), (-1, lower)):
        end = hi
        for start, a, b, d in reversed(chain):
            if start > end:
                continue
            k = max(start, lo)
            if sign == 1:
                b += d
            else:
                a, b = -a, d-1-b
            if k == end:
                t = (a*k+b)//d
                answer += sign*t*(A+k*(B+k*(D+k*G31))+t*(C+k*(E+k*G22)+t*(F+k*G13+t*G04)))
            elif not a:
                t = b//d
                if t:
                    answer += sign*12*_box(k, end, 0, t-1, c)
            else:
                if k:
                    edge = (0, 0, A+k*(B+k*(D+k*G31)), 0, B+k*(2*D+3*k*G31),
                            C+k*(E+k*G22), 0, D+3*k*G31, E+2*k*G22, F+k*G13, 0, G31, G22, G13, G04)
                else:
                    edge = weights
                answer += sign*fourth(end-k+1, a, b+a*k, d, edge)
            if k == lo:
                break
            end = k-1
    return answer//12
