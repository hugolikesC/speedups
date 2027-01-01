"""Sum a quartic on a floor line by exchanging columns with horizontal strips.

Once terms in x alone have been collected, the polynomial fits in ten
integers. At each exchange, the accrued value plus the remaining polynomial
sum equals twelve times the requested answer. Reflection leaves a slope
between zero and d/2. The final residual level h is then at most n//2.
When h is positive the next length and divisor are h and that slope, so
both at least halve. No period expansion or saved state is needed.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    c0, c1, A, c3, B, D, c6, C, E, F, c10, G, H, I, J = c
    if n == 1:
        v = b // d
        return c0 + v * (A + v * (D + v * (F + v * J)))
    if n <= 4:
        v = b // d
        w = (a + b) // d
        first = c0 + v * (A + v * (D + v * (F + v * J)))
        value = (first + c0 + c1 + c3 + c6 + c10
                 + w * (A+B+C+G + w * (D+E+H + w * (F+I + w*J))))
        if n > 2:
            for x in range(2, n):  # At most two final columns.
                y = (a*x + b) // d
                value += c0 + x*(c1 + x*(c3 + x*(c6 + x*c10)))
                p = D + x*(E + x*H) + y*(F + x*I + y*J)
                value += y*(A + x*(B + x*(C + x*G)) + y*p)
        return value
    if not (G or H or I or J):
        value = lower(n, a, b, d, c[:10])
        if c10:
            t = n * (n-1) // 2
            value += c10 * (t * (2*n-1) * (6*t-1) // 15)
        return value

    # Sums of x, x^2 and x^3. The fourth moment is s*(6*t-1)/5.
    t = n * (n-1) // 2
    s = t * (2*n-1) // 3
    cube = t*t
    value = n*c0 + t*c1 + s*c3 + cube*c6
    if c10:
        value += c10 * (s * (6*t-1) // 5)

    # Signed divmod makes each residual increment zero or one. If every
    # increment agrees, the line is affine, even with a nonzero remainder.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    h = (a * (n-1) + b) // d
    if not h or h == n-1:
        if h:
            u += 1
        if not u:
            if not v:
                return value
            return value + v * (n*(A + v*(D + v*(F + v*J)))
                                + t*(B + v*(E + v*I)) + s*(C + v*H) + cube*G)
        # Substitute u*x+v into P/y by Horner, then dot with the moments
        # of (u*x+v) times 1, x, x^2 and x^3.
        p, q = F + v*J, I + u*J
        p0, p1, p2 = D + v*p, E + v*q + u*p, H + u*q
        return (value + (A + v*p0)*(v*n + u*t) + (B + v*p1 + u*p0)*(v*t + u*s)
                + (C + v*p2 + u*p1)*(v*s + u*cube)
                + (G + u*p2)*(v*cube + u*(s*(6*t-1)//5)))

    # Use units of 1/12 and binomial factors on homogeneous terms.
    # P = y*(A + B*x + 3*C*x^2 + 4*G*x^3)
    #     + y^2*(D + 3*E*x + 6*H*x^2) + y^3*(F + 4*I*x) + J*y^4.
    value *= 12
    A, B, D, F, J = 12*A, 12*B, 12*D, 12*F, 12*J
    C, E, G, H, I = 4*C, 4*E, 3*G, 2*H, 3*I
    while True:
        if a + a > d:
            # Negate y by reflecting the numerator in d-1. The residual
            # height at x becomes x minus the old residual height.
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, G, F, I = -A, -B, -C, -G, -F, -I
            h = n-1-h

        if u:
            # Shear P(x,y) to P(x,u*x+y). In each degree repeated
            # adjacent additions p + u*q give the translated coefficients.
            # Summing the leftmost values gives the pure x term divided by u.
            p = B + u*D
            B = 2*p - B
            q, e = C + u*E, E + u*F
            f = q + u*e
            third = C + q + f
            C, E = f, e
            p0, p1, i = G + u*H, H + u*I, I + u*J
            r, k = p0 + u*p1, p1 + u*i
            g = r + u*k
            fourth = G + p0 + r + g
            G, H, I = g, k, i
            value += u * (t*A + s*p + cube*third + (s*(6*t-1)//5)*fourth)

        # Start with the top level at every column.
        w = v + h
        if w:
            value += w * (n*(A + w*(D + w*(F + w*J)))
                          + t*(B + w*(3*E + w*4*I))
                          + 3*s*(C + w*2*H) + 4*cube*G)
        if not h:
            return value // 12

        # At level z in [0,h), subtract the forward y difference at
        # v+z for x < L(z) = floor((d*z + d-b+a-1)/a). These are exactly
        # the columns where that step up to the top was unwarranted.
        odd = 2*v + 1
        pairs = v*(v+1)
        tri = 3*pairs + 1
        base = A + odd*(D + (2*pairs+1)*J) + tri*F
        linear = B + 3*odd*E + 4*tri*I
        quad = C + 2*odd*H
        offset = d-b+a-1
        if h <= 2:
            length = offset // a
            t = length * (length-1) // 2
            value -= length*base + t*(linear + (2*length-1)*quad + 4*t*G)
            if h == 2:
                # A second difference at v+1 advances to the other strip.
                middle = v + 1
                base += 2*D + 6*middle*F + (12*middle*middle + 2)*J
                linear += 6*E + 24*middle*I
                quad += 4*H
                length = (offset+d) // a
                t = length * (length-1) // 2
                value -= length*base + t*(linear + (2*length-1)*quad + 4*t*G)
            return value // 12

        # The difference in ascending powers of z has coefficients
        # base + linear*x + 3*quad*x^2 + 4*G*x^3,
        # slope + 6*e*x + 12*H*x^2, 3*f + 12*I*x, 4*J.
        # Negate its prefix sum in x. This leaves a quartic in (z,L)
        # with no L-independent terms. B,C,E,F stay even, so j is integral.
        slope = 2*D + 3*odd*F + 4*tri*J
        e, f = E + 2*odd*I, F + 2*odd*J
        j = (linear - quad) // 2
        A, B, C = j-base, 3*e-slope-2*H, 2*I-f
        D, E, F = quad-j-G, 2*H-e, 2*G-quad
        G, H, I, J = -J, -I, -H, -G
        n, a, b, d = h, d, offset, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n-1) + b) // d
        t = n * (n-1) // 2
        s = t * (2*n-1) // 3
        cube = t*t
