"""Exact sums of cubic charges on a rounded line."""


def _floors(n, a, b, d):
    # For the linear case, count the remaining strips in reverse order.
    # The endpoint quotient is their count and its remainder the next offset.
    answer = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        answer += n * (u * (n - 1) + 2 * v) // 2
        top = a * n + b
        if top < d:
            return answer
        n, b = divmod(top, d)
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n == 1:
        y = b // d
        return c0 + y * (c2 + y * (c5 + y * c9))

    cubic = c7 or c8 or c9
    mixed = cubic or c4 or c5
    sx = n * (n - 1) // 2
    sxx = sx * (2 * n - 1) // 3 if mixed or c3 else 0
    base = n * c0 + sx * (c1 + sx * c6) + sxx * c3
    if not mixed:
        return base + c2 * _floors(n, a, b, d) if c2 else base

    # Six times the remaining charge is
    # A*y + 2*B*x*y + C*y*y + 6*D*x*x*y + 6*E*x*y*y + 2*F*y*y*y.
    # These multipliers absorb all divisions in the strip transform.
    A, B, C = 6 * c2, 3 * c4, 6 * c5
    D, E, F = c7, c8, 3 * c9
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d if a else 0
        k = v + h
        if not h and not u and not k:
            break

        # First bill the affine upper line Y = u*x + k. Share the sums
        # of Y, xY and x²Y when deriving Y², xY² and Y³.
        sy = u * sx + k * n
        sxy = u * sxx + k * sx
        syy = u * sxy + k * sy
        total += A * sy + 2 * B * sxy + C * syy
        if cubic:
            sxxy = u * sx * sx + k * sxx
            sxyy = u * sxxy + k * sxy
            total += 6 * (D * sxxy + E * sxyy) + 2 * F * (u * sxyy + k * syy)
        if not h:
            break

        # Remove the excess charges. For each t below h, subtract the
        # difference P(x,u*x+v+t+1) - P(x,u*x+v+t) for 0 <= x < L(t).
        # Its sum is a cubic in t and L with no term independent of L.
        if cubic:
            e = E + F * u
            g = D + (E + e) * u
            w = C + 6 * F * v
            newC = 3 * (g - e) - B - C * u - 6 * e * v
            A = 2 * (g - F) - newC - A - (C + w) * v - w
            B, C = 3 * (e - F) - w, newC
            D, E, F = -F, -e, -g
        else:
            m = B + C * u
            A, B, C = m - A - C * (2 * v + 1), -C, -m

        # L(t) = floor((d*t + d - b + a - 1) / a). Positive h implies a > 0.
        n, a, b, d = h, d, d - b + a - 1, a
        if n == 1:
            y = b // d
            total += y * (A + y * (C + 2 * F * y))
            break
        sx = n * (n - 1) // 2
        sxx = sx * (2 * n - 1) // 3

    return base + total // 6
