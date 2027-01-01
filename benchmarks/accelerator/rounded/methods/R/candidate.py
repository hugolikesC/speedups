"""Exact cubic totals with one floor-rounded quantity."""


def _linear(n, a, b, d):
    # Reflect both axes after removing the integral part of the line.
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * (u * (n - 1) + 2 * v) // 2
        n, b = divmod(a * n + b, d)
        if not n:
            return total
        a, d = d, a


def _quadratic(n, a, b, d, A, B, C):
    # (A + B*x)*y + C*choose(y,2), with no pure x terms.
    total, sign = 0, 1
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a + a > d:
            # Negating y complements its remainder, making the next
            # denominator at most d/2. choose(-y,2) = choose(y,2) + y.
            u, v, a, b = -u - 1, -v, d - a, d - 1 - b
            A, B = C - A, -B
        h = (a * (n - 1) + b) // d
        w = v + h
        t = n * (n - 1) // 2
        # Sum twice the polynomial at the upper line y = u*x + w.
        total += sign * ((2*A + C*(w-1)) * (n*w + u*t)
                         + (2*B + C*u) * (w*t + u*(t*(2*n-1)//3)))
        if not h:
            return total // 2
        # Strip j is missing for x < ceil((d*(j+1)-b)/a). Summing
        # the first difference there exchanges the shifted B and C.
        A, B, C = A + C*v, C, B + C*u
        n, a, b, d = h, d, d - b + a - 1, a
        sign = -sign


def _cubic(n, a, b, d, A, B, C, D, E, F):
    # (A + B*x + D*choose(x,2))*y + (C + E*x)*choose(y,2) + F*choose(y,3).
    total, sign = 0, 1
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a + a > d:
            # Also choose(-y,3) = -choose(y,3) - 2*choose(y,2) - y.
            u, v, a, b = -u - 1, -v, d - a, d - 1 - b
            A, B, C, D, F = C - A - F, E - B, C - 2*F, -D, -F
        h = (a * (n - 1) + b) // d
        w = v + h
        t = n * (n - 1) // 2
        s = t * (2*n - 1) // 3

        # At y = u*x+w the polynomial times six factors into y and
        # a quadratic. Weight its terms by the sums of y, xy and x²y.
        base = 3*C + F*(w-2)
        slope = 3*E + F*u
        p = 6*A + (w-1)*base
        q = 6*B - 3*D + u*base + (w-1)*slope
        r = 3*D + u*slope
        total += sign * (p*(w*n + u*t) + q*(w*t + u*s) + r*(w*s + u*t*t))
        if not h:
            return total // 6

        # Shift y by u*x+v. Differencing in the residual height and
        # summing x < L maps choose(x,i)*choose(y,j) to
        # choose(t,j-1)*choose(L,i+1), where L is the next floor line.
        A, B, C, D, E, F = (
            A + C*v + F*v*(v-1)//2,
            C + F*v,
            B + C*u + E*(u+v) + F*u*(2*v+u-1)//2,
            F,
            E + F*u,
            D + u*(2*E + F*u),
        )
        n, a, b, d = h, d, d - b + a - 1, a
        sign = -sign


def solve(n, a, b, d, c):
    """Sum the ten ordered monomials for x in range(n), y=(a*x+b)//d."""
    if n < 2:
        if not n:
            return 0
        y = b // d
        return c[0] + y * (c[2] + y * (c[5] + y*c[9]))

    # Pure x powers never enter the decreasing-denominator recurrence.
    total = c[0] * n
    if c[1] or c[3] or c[6]:
        t = n * (n-1) // 2
        total += t * (c[1] + t*c[6])
        if c[3]:
            total += c[3] * (t*(2*n-1)//3)
    if c[7] or c[8] or c[9]:
        return total + _cubic(n, a, b, d, c[2]+c[5]+c[9], c[4]+c[7]+c[8],
                              2*c[5]+6*c[9], 2*c[7], 2*c[8], 6*c[9])
    if c[4] or c[5]:
        return total + _quadratic(n, a, b, d, c[2]+c[5], c[4], 2*c[5])
    if c[2]:
        total += c[2] * _linear(n, a, b, d)
    return total
