"""Exact cubic totals on an integer line rounded down."""


def _line(n, x1, x2, k, g, p, q, r, s, t, u):
    # Substitute y=k*x+g into y*(p+q*x+r*x*x+y*(s+t*x+u*y)).
    # x1 and x2 are sums of x and x*x. The cube sum is x1*x1.
    if not k:
        return g * (n*(p + g*(s + g*u)) + x1*(q + g*t) + x2*r)
    m, w = s + g*u, t + k*u
    return ((k*x1 + g*n) * (p + g*m)
            + (k*x2 + g*x1) * (q + k*m + g*w)
            + (k*x1*x1 + g*x2) * (r + k*w))


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, p, c3, q, s, c6, r, t, u = c
    if n == 1:
        y = b // d
        return c0 + y*(p + y*(s + y*u))
    x1 = n*(n-1)//2
    x2 = x1*(2*n-1)//3
    pure = n*c0 + x1*c1 + x2*c3 + x1*x1*c6
    if not (p or q or s or r or t or u):
        return pure

    # Python divmod gives a nonnegative remainder for both signs.
    k, a = divmod(a, d)
    if not a:
        return pure + _line(n, x1, x2, k, b//d, p, q, r, s, t, u)
    v, b = divmod(b, d)
    h = (a*(n-1) + b) // d
    if not h or h == n-1:
        # The remainder rises by zero or one per step. At either extreme
        # its entire path is affine, even if neither input divides evenly.
        if h:
            k += 1
        if not (k or v):
            return pure
        return pure + _line(n, x1, x2, k, v, p, q, r, s, t, u)

    if not (q or s or r or t or u):
        # Just the number of cells under the line. Read the columns
        # in reverse order, counting each from the right edge.
        cells = k*x1 + v*n
        while a:
            n, b = divmod(a*n + b, d)
            if not n:
                break
            k, rem = divmod(d, a)
            v, b = divmod(b, a)
            cells += n * (k*(n-1) + 2*v) // 2
            d, a = a, rem
        return pure + p*cells

    cubic = r or t or u
    if cubic:
        # Keep six times the active terms in the basis
        # p*y + 2q*x*y + 6r*x*x*y + s*y*y + 6t*x*y*y + 2u*y*y*y.
        p, q, s, u = 6*p, 3*q, 6*s, 3*u
    else:
        # For quadratics use p*y + 2q*x*y + s*y*y at twice the scale.
        p, s = 2*p, 2*s
    total, sign = 0, 1
    while True:
        # For a steep remainder use -y instead. The new remainder counts
        # x-z, where z=(a*x+b)//d. Only odd powers of y change sign.
        if a+a > d:
            k, a = -k-1, d-a
            v, b = -v, d-1-b
            h = n-1-h
            p, q, r, u = -p, -q, -r, -u

        # Sum the upper line k*x+v+h. Subtract missing strips below it.
        g = v + h
        if cubic:
            total += sign * _line(n, x1, x2, k, g, p, 2*q, 6*r, s, 6*t, 2*u)
        else:
            total += sign * ((k*x1 + g*n)*(p + g*s) + (k*x2 + g*x1)*(2*q + k*s))
        if not h:
            return pure + total // (6 if cubic else 2)

        # The missing strip is the sum over x < L of
        # P(x,k*x+v+j+1) - P(x,k*x+v+j). In the shifted polynomial
        # cross, new_u, square and new_t are the q, r, s and t slots.
        # Summing 2*x gives L*(L-1) and 6*x*x gives L*(L-1)*(2*L-1).
        if cubic:
            new_t = t + k*u
            new_u = r + k*(t + new_t)
            cross = q + k*s + 6*v*new_t
            square = s + 6*v*u
            new_q = square + 3*(u - new_t)
            p += v*(s + square) + new_q - cross + new_u - u
            s = cross + 3*(new_t - new_u)
            q, r, t, u = new_q, u, new_t, new_u
        else:
            cross = q + k*s
            p += (2*v + 1)*s - cross
            q, s = s, cross

        # L = floor((d*j+d-b+a-1)/a). Its denominator is at most d/2.
        if h == 1:
            # Only j=0 is left, so evaluate its polynomial directly.
            length = (d - b + a - 1) // a
            strip = length * (p + length*(s + 2*u*length))
            return pure + (total - sign*strip) // (6 if cubic else 2)
        sign = -sign
        k, rem = divmod(d, a)
        v, b = divmod(d - b + a - 1, a)
        n, a, d = h, rem, a
        h = (a*(n-1) + b) // d
        x1 = n*(n-1)//2
        x2 = x1*(2*n-1)//3
