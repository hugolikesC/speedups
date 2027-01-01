"""Exact rounded totals by counting the suffix above each horizontal level."""


def _linear(n, a, b, d):
    # Only the sum of y is needed. No mixed moments or recursion.
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * (u * (n - 1) + 2 * v) // 2
        top = a * n + b
        if top < d:
            return total
        n, b = divmod(top, d)
        a, d = d, a


def _quadratic(n, a, b, d, f, g, h):
    # Accumulate twice the answer with polynomial f*y + 2*g*x*y + h*y*y.
    f *= 2
    h *= 2
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        # Remove the part independent of the residual z = y - u*x - v.
        if u:
            tri = n * (n - 1) // 2
            shifted = g + u*h
            total += (f + v*h) * (v*n + u*tri)
            total += (g + shifted) * (v*tri + u*(tri*(2*n-1)//3))
            g = shifted
        elif v:
            total += n * v * (f + v*h + g*(n-1))
        top = a*n + b
        if top < d:
            return total // 2
        height, b = divmod(top, d)
        # A suffix of length L has twice its index sum equal to L*(2*n-1-L).
        f += h * (2*(v + height) - 1) + g * (2*n - 1)
        g, h = -h, -g
        n, a, d = height, d, a


def _cubic(n, a, b, d):
    # Return the sums of y, xy, y², x²y, xy² and y³ in that order.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    top = a*n + b
    edge = 2*n - 1
    if top < d:
        z = xz = zz = xxz = xzz = zzz = 0
    else:
        height, r = divmod(top, d)
        # Residual >= height-t on the last L = (d*t+r)//a indices.
        z, tl, ll, ttl, tll, lll = _cubic(height, d, r, a)
        high = 2*height - 1
        xz = (edge*z - ll) // 2
        xxz = ((6*n*(n-1)+1)*z - 3*edge*ll + 2*lll) // 6
        zz = high*z - 2*tl
        xzz = high*xz - edge*tl + tll
        zzz = (3*height*(height-1)+1)*z - 3*(high*tl - ttl)

    if not (u or v):
        return z, xz, zz, xxz, xzz, zzz
    tri = n*(n-1)//2
    sq = tri*edge//3
    y = z + u*tri + v*n
    xy = xz + u*sq + v*tri
    xxy = xxz + u*tri*tri + v*sq
    # Expand differences of powers using y-z = u*x+v.
    yy = zz + u*(xy+xz) + v*(y+z)
    xyy = xzz + u*(xxy+xxz) + v*(xy+xz)
    yyy = zzz + u*(xyy+2*xzz+u*xxz+v*xz) + v*(yy+2*zz+u*xz+v*z)
    return y, xy, yy, xxy, xyy, yyy


def _prefix(end, width, linear, square, cube):
    # A signed discrete primitive of the charge at floor(x/width).
    q, tail = divmod(end, width)
    tri = q*(q-1)//2
    full = tri*(linear + cube*tri) + square*(tri*(2*q-1)//3)
    return width*full + tail*q*(linear + q*(square + cube*q))


def solve(n, a, b, d, c):
    if not n:
        return 0
    constant, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if n <= 2:
        k = b//d
        total = constant + k*(y + k*(yy + k*yyy))
        if n == 2:
            k = (a+b)//d
            total += constant+x+xx+xxx + k*(y+xy+xxy + k*(yy+xyy+k*yyy))
        return total

    total = n*constant
    if x or xx or xxx:
        tri = n*(n-1)//2
        total += tri*(x + xxx*tri) + xx*(tri*(2*n-1)//3)

    if not (xy or xxy or xyy):
        if not (yy or yyy):
            return total + y*_linear(n, a, b, d) if y else total
        # Reversal is safe here because the x-only terms are already summed.
        if a < 0:
            b += (n-1)*a
            a = -a
        span = (n-1)*a
        if span < d:
            # Only k and k+1 can occur. Count the latter from the right.
            k, offset = divmod(b, d)
            total += n*k*(y + k*(yy + k*yyy))
            over = span + offset - d
            if over >= 0:
                delta = y + yy*(2*k+1) + yyy*(3*k*(k+1)+1)
                total += (over//a + 1)*delta
            return total
        if d % a == 0:
            # Equal-length plateaus, including partial end groups.
            start, width = b//a, d//a
            return (total + _prefix(start+n, width, y, yy, yyy)
                    - _prefix(start, width, y, yy, yyy))

    if not (xxy or xyy or yyy):
        return total + _quadratic(n, a, b, d, y, xy, yy)
    sy, sxy, syy, sxxy, sxyy, syyy = _cubic(n, a, b, d)
    return total + y*sy + xy*sxy + yy*syy + xxy*sxxy + xyy*sxyy + yyy*syyy
