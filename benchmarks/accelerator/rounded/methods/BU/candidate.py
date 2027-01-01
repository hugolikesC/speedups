"""Sum a cubic in x and floor((a*x+b)/d) using reversed strip widths."""


def _first(n, a, b, d):
    # Only sum(y) is needed. An extra strip of width zero is harmless.
    result = 0
    while n:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        result += n * (u * (n - 1) + 2 * v) // 2
        n, b = divmod(a * n + b, d)
        a, d = d, a
    return result


def _moments(n, a, b, d, cubic):
    # y = u*x + v +/- z. Reflection uses -floor(k/d) = floor((d-1-k)/d).
    u, r = divmod(a, d)
    v, s = divmod(b, d)
    flip = 2 * r > d
    if flip:
        u, r, s = u + 1, d - r, d - 1 - s

    h, residue = divmod(r * (n - 1) + s, d)
    z = xz = zz = xxz = xzz = zzz = 0
    if h:
        # At level h-k, the final W(k) columns contribute, where
        # W(k) = floor((d*k + r*n + s - h*d)/r), k = 0,...,h-1.
        start = residue + r
        if h <= 2:
            top = start // r
            lower = (start + d) // r if h == 2 else 0
            w = top + lower
            kw = lower
            ww = top * top + lower * lower
            if cubic:
                kkw = lower
                kww = lower * lower
                www = top**3 + lower**3
        else:
            w, kw, ww, kkw, kww, www = _moments(h, d, start, r, cubic)

        # Suffix sums in x and successive differences of the level powers.
        edge, level = 2 * n - 1, 2 * h - 1
        z = w
        xz = (edge * w - ww) // 2
        zz = level * w - 2 * kw
        if cubic:
            xxz = edge * xz - n * (n - 1) * w + (www - w) // 3
            xzz = level * xz - edge * kw + kww
            zzz = (3 * h * (h - 1) + 1) * w - 3 * (level * kw - kkw)
        if flip:
            z, xz, xxz, zzz = -z, -xz, -xxz, -zzz

    if u or v:
        # Add p = u*x + v to the signed residual. Each name denotes
        # a sum of products, so xp means sum(x*p) over the current range.
        sx = n * (n - 1) // 2
        sxx = sx * (2 * n - 1) // 3
        p = u * sx + v * n
        xp = u * sxx + v * sx
        pp = u * xp + v * p
        pz = u * xz + v * z
        if cubic:
            xxp = u * sx * sx + v * sxx
            xpp = u * xxp + v * xp
            xpz = u * xxz + v * xz
            zzz += u * xpp + v * pp + 3 * (u * (xzz + xpz) + v * (zz + pz))
            xzz += xpp + 2 * xpz
            xxz += xxp
        zz += pp + 2 * pz
        xz += xp
        z += p
    return z, xz, zz, xxz, xzz, zzz


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n <= 2:
        y = b // d
        total = c0 + y * (c2 + y * (c5 + y * c9))
        if n == 2:
            y = (a + b) // d
            total += c0 + c1 + c3 + c6 + y * (c2 + c4 + c7 + y * (c5 + c8 + y * c9))
        return total

    sx = n * (n - 1) // 2
    total = n * c0 + sx * c1
    if c3:
        total += c3 * (sx * (2 * n - 1) // 3)
    if c6:
        total += c6 * sx * sx
    cubic = c7 or c8 or c9
    if not (cubic or c4 or c5):
        return total + c2 * _first(n, a, b, d) if c2 else total
    y, xy, yy, xxy, xyy, yyy = _moments(n, a, b, d, cubic)
    total += c2 * y + c4 * xy + c5 * yy
    if cubic:
        total += c7 * xxy + c8 * xyy + c9 * yyy
    return total
