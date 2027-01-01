"""Exact cubic totals on an affine floor sequence."""


def _count(n, a, b, d):
    """The first moment alone needs no return pass."""
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * (u * (n - 1) + 2 * v) // 2
        top = a * n + b
        if top - a < d:
            return total
        n, b = divmod(top, d)
        a, d = d, a


def _moments(n, a, b, d, cubic):
    """Return totals of y, xy, yy and optionally xxy, xyy, yyy."""
    if n == 1:
        q = b // d
        return q, 0, q*q, 0, 0, q*q*q if cubic else 0

    # Write the original ordinate as y = u*x + v + z, with z >= 0.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    top = a*n + b
    nx = 2*n - 1
    if top - a < d:
        # Every z is zero. Raising the power of y multiplies by u*x+v.
        if not (u or v):
            return 0, 0, 0, 0, 0, 0
        sx = n*(n-1) // 2
        sxx = sx*nx // 3
        y = u*sx + v*n
        xy = u*sxx + v*sx
        yy = u*xy + v*y
        if not cubic:
            return y, xy, yy, 0, 0, 0
        xxy = u*sx*sx + v*sxx
        xyy = u*xxy + v*xy
        return y, xy, yy, xxy, xyy, u*xyy + v*yy

    # Strip i at height h-i covers exactly the last floor((d*i+r)/a)
    # positions, possibly none. Each variable below denotes a sum.
    h, r = divmod(top, d)
    w, iw, ww, iiw, iww, www = _moments(h, d, r, a, cubic)
    nh = 2*h - 1
    z = w
    xz = (nx*w - ww) // 2
    zz = nh*w - 2*iw
    if cubic:
        # Sum x^2 over each suffix by differencing square sums.
        # Vertical weights are successive differences of powers.
        twice_sx = n*(n-1)
        xxz = nx*xz - twice_sx*w + (www - w) // 3
        xzz = nh*xz - nx*iw + iww
        zzz = w + 3*(h*(h-1)*w - nh*iw + iiw)
        if not (u or v):
            return z, xz, zz, xxz, xzz, zzz
        sx = twice_sx // 2
    else:
        if not (u or v):
            return z, xz, zz, 0, 0, 0
        sx = n*(n-1) // 2

    # Restore the affine part using y^2-z^2 = (u*x+v)*(y+z).
    sxx = sx*nx // 3
    if not v:
        y = z + u*sx
        xy = xz + u*sxx
        yy = zz + u*(xy + xz)
        if not cubic:
            return y, xy, yy, 0, 0, 0
        xxy = xxz + u*sx*sx
        xyy = xzz + u*(xxy + xxz)
        yyy = zzz + u*(xyy + 2*xzz + u*xxz)
    else:
        y = z + u*sx + v*n
        xy = xz + u*sxx + v*sx
        if not cubic:
            return y, xy, zz + u*(xy + xz) + v*(y + z), 0, 0, 0
        cross = u*xz + v*z
        yy = zz + cross + u*xy + v*y
        xxy = xxz + u*sx*sx + v*sxx
        xcross = u*xxz + v*xz
        xyy = xzz + xcross + u*xxy + v*xy
        # y^3-z^3 = (u*x+v) * (y^2 + 2*z^2 + (u*x+v)*z).
        yyy = zzz + u*(xyy + 2*xzz + xcross) + v*(yy + 2*zz + cross)
    return y, xy, yy, xxy, xyy, yyy


def solve(n, a, b, d, c):
    if not n:
        return 0
    base, cx, cy, cxx, cxy, cyy, cxxx, cxxy, cxyy, cyyy = c
    if n == 1:
        q = b // d
        return base + q*(cy + q*(cyy + q*cyyy))

    sx = n*(n-1) // 2
    total = base*n + cx*sx
    if cxx:
        total += cxx * (sx*(2*n - 1) // 3)
    if cxxx:
        total += cxxx*sx*sx
    cubic = cxxy or cxyy or cyyy
    if not (cxy or cyy or cubic):
        return total + cy*_count(n, a, b, d) if cy else total

    y, xy, yy, xxy, xyy, yyy = _moments(n, a, b, d, cubic)
    total += cy*y + cxy*xy + cyy*yy
    if cubic:
        total += cxxy*xxy + cxyy*xyy + cyyy*yyy
    return total
