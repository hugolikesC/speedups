"""Exact cubic sums with a rounded affine quantity and no stored state."""


def _validate(n, a, b, d, coefficients):
    if type(n) is not int or type(a) is not int or type(b) is not int or type(d) is not int:
        raise TypeError("length and line parameters must be plain integers")
    if not 0 <= n <= 10**15:
        raise ValueError("length must be between zero and 10**15")
    if abs(a) > 10**15 or abs(b) > 10**15 or not 1 <= d <= 10**15:
        raise ValueError("use signed line coefficients within 10**15 and divisor in 1..10**15")
    if type(coefficients) is not tuple:
        raise TypeError("expected a plain coefficient tuple")
    if len(coefficients) != 10:
        raise ValueError("expected ten coefficients")
    for value in coefficients:
        if type(value) is not int:
            raise TypeError("coefficients must be plain integers")
        if abs(value) > 10**6:
            raise ValueError("coefficient magnitude exceeds one million")


def rounded_sum(n, a, b, d, coefficients):
    """Total weights of 1, x, y, x², xy, y², x³, x²y, xy², y³ for y=(a*x+b)//d."""
    _validate(n, a, b, d, coefficients)
    return _solve(n, a, b, d, coefficients)


def rounded_query(source, params):
    """Read a bounded sum over one rounded line without executing its source."""
    from ._rounded_query import read
    return _solve(*read(source, params))


def _linear(n, a, b, d):
    # For reduced a,b and level k >= 1, the occupied width is
    # floor((a*n+b-d*k)/a) until it reaches zero. Reverse the levels
    # to get a new floor sum with slope d/a and intercept (stop % d)/a.
    total = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * (u * (n - 1) + 2 * v) // 2
        stop = a * n + b
        if stop < d + a:
            return total
        n, b = divmod(stop, d)
        a, d = d, a


def _solve(n, a, b, d, c):
    """Sum all ten cost terms for a valid floor schedule."""
    if not n:
        return 0
    c0, c1, A, c3, B, D, c6, C, E, F = c
    if n == 1:
        y = b // d
        return c0 + y * (A + y * (D + y * F))

    # Strip off terms independent of the rounded quantity.
    t = n * (n - 1) // 2
    total = n * c0 + t * c1
    if c3:
        total += c3 * t * (2 * n - 1) // 3
    if c6:
        total += c6 * t * t

    cubic = C or E or F
    if not cubic and not (B or D):
        return total + A * _linear(n, a, b, d) if A else total

    # The remaining polynomial P is stored in scaled units.
    # Cubic   P = y*(A + 3*B*x + 3*C*x² + y*(3*D + 3*E*x + F*y))
    # Lower   P = y*(A + 2*B*x + D*y)
    if cubic:
        scale = 6
        A, B, C, D, E, F = 6*A, 2*B, 2*C, 2*D, 2*E, 6*F
    else:
        scale = 2
        A, D = 2*A, 2*D
    total *= scale

    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a + a > d:
            # Reflect y to -y, using -floor(z/d) = floor((d-1-z)/d).
            # This halves the denominator or better on the next step.
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, F = -A, -B, -C, -F

        h = (a * (n - 1) + b) // d
        r = v + h
        # Sum the upper edge P(x,u*x+r). The weights are sums of
        # (u*x+r) times 1, x and x². No moment table is needed.
        if not u:
            # A horizontal edge is common on the first reduction.
            if r and cubic:
                total += r * (n*(A+r*(3*D+r*F)) + 3*t*(B+r*E) + C*t*(2*n-1))
            elif r:
                total += r * (n*(A+r*D) + 2*t*B)
        else:
            p = r*n + u*t
            s = t * (2*n-1) // 3
            q = r*t + u*s
            if cubic:
                g = A + r * (3*D + r*F)
                j = 3*(B + r*E) + u*(3*D + 2*r*F)
                k = 3*C + u*(3*E + u*F)
                total += g*p + j*q + k*(r*s + u*t*t)
            else:
                total += (A+r*D)*p + (2*B+u*D)*q
        if not h:
            return total // scale

        # For strip z subtract the prefix of P(x,w+1)-P(x,w)
        # over x < L, where w = u*x+v+z. This gives a new cost
        # polynomial in (z,L) with no term independent of L.
        if cubic:
            # The difference is constant + 3*(linear*x + f*x² +
            # slope*z + 2*e*x*z + F*z²).
            twice = 2*v + 1
            slope = 2*D + twice*F
            e = E + u*F
            f = C + u*(E+e)
            constant = A + 3*twice*D + (3*v*(v+1)+1)*F
            linear = B + twice*E + u*slope
            if h == 1:
                # Only z=0 remains. Sum constant + 3*linear*x + 3*f*x².
                length = (d-b+a-1) // a
                pairs = length*(length-1) // 2
                tail = length*constant + pairs*(3*linear + (2*length-1)*f)
                return (total - tail) // scale
            # linear-f has the parity of B+E-C, initially even.
            # Its invariant survives because the new B+E-C equals F-slope.
            j = (linear - f) // 2
            A, B, C, D, E, F = 3*j+f-constant, e-slope, -F, -j, -e, -f
        else:
            j = B + u*D
            constant = A + (2*v+1)*D
            if h == 1:
                length = (d-b+a-1) // a
                return (total - length*(constant + j*(length-1))) // scale
            A, B, D = j-constant, -D, -j

        # L = floor((d*z + d-b+a-1)/a). Positive h implies a > 0.
        n, a, b, d = h, d, d-b+a-1, a
        t = n * (n - 1) // 2
