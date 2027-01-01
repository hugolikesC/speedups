"""Sum a cubic in x and floor((a*x+b)/d) by transforming its coefficients."""


def _floors(n, a, b, d):
    """Linear case. Count each strip from the right, tallest strip first."""
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += u * (n * (n - 1) // 2) + v * n
        end = a * n + b
        if end < d:
            return total
        n, b = divmod(end, d)
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, cy, c2, xy, yy, c3, xxy, xyy, yyy = c
    if n <= 2:
        y = b // d
        first = c0 + y * (cy + y * (yy + y * yyy))
        if n == 1:
            return first
        z = (a + b) // d
        return (first + c0 + c1 + c2 + c3
                + z * (cy + xy + xxy + z * (yy + xyy + z * yyy)))

    # Terms independent of the rounded quantity need only one summation.
    tri = n * (n - 1) // 2
    fixed = n * c0 + tri * (c1 + tri * c3) + c2 * tri * (2 * n - 1) // 3
    cubic = xxy or xyy or yyy
    if not (xy or yy or cubic):
        return fixed + cy * _floors(n, a, b, d) if cy else fixed

    # The following polynomial represents six times the remaining cost.
    # A*y + 6B*x*y + 3C*y^2 + 6D*x^2*y + 6E*x*y^2 + 2F*y^3.
    A, B, C, D, E, F = 6 * cy, xy, 2 * yy, xxy, xyy, 3 * yyy
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        w = v + h

        # Replace the normalized floor by its maximum h. Sum the polynomial
        # along y = u*x + w, using sum(x^2) = tri*(2*n-1)/3.
        B1 = B + u * C
        if not u:
            # A horizontal top edge needs no change of slope.
            D1, E1 = D, E
            if cubic:
                constant = A + w * (3 * C + 2 * F * w)
                total += w * (n * constant + 2 * tri * (3 * (B + w * E) + (2 * n - 1) * D))
            else:
                total += w * (n * (A + 3 * C * w) + 6 * tri * B)
        elif cubic:
            E1 = E + u * F
            D1 = D + u * (E + E1)
            linear = A * u + 6 * w * (B1 + w * E1)
            square = u * (B + B1) + 2 * w * D1
            cube = 2 * u * (3 * D + u * (2 * E + E1))
            total += n * w * (A + w * (3 * C + 2 * F * w))
            total += tri * (linear + (2 * n - 1) * square + tri * cube)
        else:
            total += n * w * (A + 3 * C * w)
            total += tri * (A * u + 6 * w * B1 + (2 * n - 1) * u * (B + B1))
        if not h:
            break

        # Strip t is missing for x < L = ceil((d*(t+1)-b)/a).
        # The next polynomial is minus the sum of the single-step increase
        # from y = u*x + v + t to y+1 for x in [0,L). Its variables are t,L.
        k = 2 * v + 1
        if cubic:
            mixed = B1 + k * E1
            A = 3 * mixed - D1 - A - 3 * C * k - F * (6 * v * (v + 1) + 2)
            B, C = E1 - C - k * F, D1 - mixed
            D, E, F = -F, -E1, -D1
        else:
            A, B, C = 3 * (B1 - C * k) - A, -C, -B1

        n, a, b, d = h, d, d - b + a - 1, a
        if n == 1:
            z = b // d
            total += z * (A + z * (3 * C + 2 * F * z))
            break
        tri = n * (n - 1) // 2
    return fixed + total // 6
