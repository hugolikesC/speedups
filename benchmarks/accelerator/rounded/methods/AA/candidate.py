"""Signed floor sums by transposing strips in a binomial basis."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n == 1:
        y = b // d
        return c0 + y * (c2 + y * (c5 + y * c9))

    # Pure powers of x never recur after the first transposition.
    sx = n * (n - 1) // 2
    total = c0 * n + c1 * sx
    if c3:
        total += c3 * (sx * (2 * n - 1) // 3)
    if c6:
        total += c6 * sx * sx
    cubic = c7 or c8 or c9
    if not (cubic or c4 or c5):
        if not c2:
            return total
        # Only the signed weight of the outstanding strip changes.
        while True:
            u, a = divmod(a, d)
            v, b = divmod(b, d)
            h = (a * (n - 1) + b) // d
            total += c2 * (n * (u * (n - 1) + 2 * (v + h)) // 2)
            if not h:
                return total
            c2 = -c2
            n, a, b, d = h, d, d - b + a - 1, a

    # fij multiplies binom(x,i) * binom(y,j). For instance
    # y^3 = binom(y,1) + 6*binom(y,2) + 6*binom(y,3).
    f01, f11, f02 = c2 + c5 + c9, c4 + c7 + c8, 2 * c5 + 6 * c9
    f21, f12, f03 = 2 * c7, 2 * c8, 6 * c9
    subtract = False
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d

        # Replace the remaining floor by its maximum h. For the resulting
        # line Y = u*x + r, sum Y, xY and the falling product Y(Y-1).
        r = v + h
        sxx = sx * (2 * n - 1) // 3
        y = u * sx + r * n
        xy = u * sxx + r * sx
        yy = u * xy + (r - 1) * y
        part = f01 * y + f11 * xy
        if cubic:
            xxy = u * sx * sx + r * sxx
            xyy = u * xxy + (r - 1) * xy
            pairs = f02 * yy + f21 * (xxy - xy) + f12 * xyy
            part += (3 * pairs + f03 * (u * xyy + (r - 2) * yy)) // 6
        else:
            part += f02 * (yy // 2)
        total = total - part if subtract else total + part
        if not h:
            return total

        # Expand at y = u*x + v + t. Differencing in t and summing
        # over x < L sends (i,j) to (j-1,i+1) in variables (t,L).
        if cubic:
            # Reuse the constant and linear parts of the translated
            # binom(t,2) coefficient in the other three expansions.
            g11 = f02 + f03 * v
            g12 = f12 + f03 * u
            g01 = f01 + (f02 + g11 - f03) * v // 2
            g02 = f11 + f12 * v + (2 * g11 + f12 + g12 - f03) * u // 2
            g03 = f21 + (f12 + g12) * u
            f01, f11, f02, f21, f12, f03 = g01, g11, g02, f03, g12, g03
        else:
            f01, f11, f02 = f01 + f02 * v, f02, f11 + f02 * u

        # L = floor((d*t + d - b + a - 1) / a). A positive height
        # guarantees 0 < a < d. No return stack is needed.
        n, a, b, d = h, d, d - b + a - 1, a
        sx = n * (n - 1) // 2
        subtract = not subtract
