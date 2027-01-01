"""Exact fourth-degree sums by shearing homogeneous powers.

After removing pure x terms, multiply the polynomial by 12. Store it as

  P = y (A + 2Bx + 6Cx² + 4Dx³)
    + y²(E + 6Fx + 6Gx²) + y³(2H + 4Ix) + Jy⁴.

This choice makes both a linear substitution and the sum of each difference
over a prefix division-free on the coefficients. Each step subtracts those
prefixes from a straight upper edge. The accumulated result remains in
twelfths until the last strip, so the final division is exact. Each new
denominator is at most half the previous one. This gives logarithmically
many arithmetic steps in d with a constant number of integer registers.
"""


def solve(n, a, b, d, c, lower):
    """Sum the fifteen weights in increasing total degree, then y degree."""
    if not n:
        return 0
    k0, k1, A, k2, B, E, k3, C, F, H, k4, D, G, I, J = c
    if n <= 3:
        y = b // d
        first = k0 + y*(A + y*(E + y*(H + y*J)))
        if n == 1:
            return first
        y = (a+b) // d
        pair = (first + k0 + k1 + k2 + k3 + k4
                + y*(A+B+C+D + y*(E+F+G + y*(H+I + y*J))))
        if n == 2:
            return pair
        y = (2*a+b) // d
        return (pair + k0 + 2*k1 + 4*k2 + 8*k3 + 16*k4
                + y*(A+2*B+4*C+8*D + y*(E+2*F+4*G + y*(H+2*I+y*J))))

    if not (D or G or I or J):
        if not k4:
            return lower(n, a, b, d, c[:10])
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        fourth = k4*(s*(6*t-1)//5)
        if not (A or B or E or C or F or H):
            return n*k0 + t*(k1+t*k3) + s*k2 + fourth
        return fourth + lower(n, a, b, d, c[:10])

    # Use y = u*x + v + floor((a*x+b)/d) after optionally reflecting it.
    # The identity -floor(t/d) = floor((d-1-t)/d) includes exact multiples.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if 2*a > d or (u == -1 and 2*a == d):
        a, b, u, v = d-a, d-1-b, -1-u, -v
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    h = (a*(n-1) + b) // d

    # Power sums of x through degree four are n, t, s, t² and q.
    width = n*(n-1)
    odd = 2*n-1
    t = width//2
    s = t*odd//3
    q = s*(3*width-1)//5 if k4 or u else 0
    value = n*k0 + t*(k1+t*k3) + s*k2 + q*k4
    if not u and h <= 1:
        # At most two constant levels. Skip a zero level altogether.
        if h:
            m = (d-b+a-1)//a
            p = m*(m-1)//2
            r = p*(2*m-1)//3
            w = v+1
            if w:
                value += w*((n-m)*(A+w*(E+w*(H+w*J))) + (t-p)*(B+w*(F+w*I))
                            + (s-r)*(C+w*G) + (t-p)*(t+p)*D)
            n, t, s = m, p, r
        if v:
            value += v*(n*(A+v*(E+v*(H+v*J))) + t*(B+v*(F+v*I)+t*D) + s*(C+v*G))
        return value

    if not h:
        # Fold the single straight line into the cubic factor of y.
        p = t*t
        if not v:
            return value + u*(t*A + s*(B+u*E) + p*(C+u*(F+u*H))
                              + q*(D+u*(G+u*(I+u*J))))
        r, z = H+v*J, I+u*J
        e, f, g = E+v*r, F+u*r+v*z, G+u*z
        return (value + (v*n+u*t)*(A+v*e) + (v*t+u*s)*(B+u*e+v*f)
                + (v*s+u*p)*(C+u*f+v*g) + (v*p+u*q)*(D+u*g))

    A, B, C, D = 12*A, 6*B, 2*C, 3*D
    E, F, G, H, I, J = 12*E, 2*F, 2*G, 6*H, 3*I, 12*J
    value *= 12

    while True:
        # Shear y to u*x+z. Successive triangular additions on each
        # homogeneous row supply the coefficients of positive z powers.
        # The pure fourth power is u*(D+D1+D2+D3), and likewise below.
        if u:
            B1 = B + u*E
            C1 = C + u*F
            F += u*H
            C2 = C1 + u*F
            D1 = D + u*G
            G += u*I
            D2 = D1 + u*G
            I += u*J
            G += u*I
            D3 = D2 + u*G
            value += u*(t*(A + width*(C+C1+C2)) + s*(B+B1) + q*(D+D1+D2+D3))
            B, C, D = B1, C2, D3

        # Charge the remaining terms at the top level z = v+h.
        r = v+h
        if r:
            value += r*(n*(A+r*(E+r*(2*H+r*J)))
                        + width*(B+r*(3*F+2*r*I) + odd*(C+r*G) + width*D))
        if not h:
            return value // 12

        # The difference from v+z to v+z+1 of the sheared polynomial is
        #   alpha + 2 beta x + 6 gamma x² + 4 D x³
        #   + 2z (epsilon + 6 phi x + 6 G x²)
        #   + 6z² (eta + 2 I x) + 4 J z³.
        if v == 0:
            alpha, beta, gamma = A+E+2*H+J, B+3*F+2*I, C+G
            epsilon, phi, eta = E+3*H+2*J, F+I, H+J
        elif v == -1:
            alpha, beta, gamma = A-E+2*H-J, B-3*F+2*I, C-G
            epsilon, phi, eta = E-3*H+2*J, F-I, H-J
        else:
            w = 2*v+1
            triple = 3*w
            p = v*(v+1)
            f = 6*p+2
            alpha = A + w*(E+(2*p+1)*J) + f*H
            beta = B + triple*F + f*I
            gamma = C + w*G
            epsilon = E + triple*H + f*J
            phi = F + w*I
            eta = H + w*J

        # Strip z is missing exactly when a*x+b < d*(z+1). Subtract
        # the difference for x < L = ceil((d*(z+1)-b)/a). One or two
        # strips can be charged directly using the sums of x^0 to x^3.
        if h <= 2:
            m = (d-b+a-1)//a
            value -= m*(alpha+(m-1)*(beta+(2*m-1)*gamma + m*(m-1)*D))
            if h == 2:
                m = (2*d-b+a-1)//a
                alpha += 2*(epsilon+3*eta+2*J)
                beta += 6*(phi+I)
                gamma += 2*G
                value -= m*(alpha+(m-1)*(beta+(2*m-1)*gamma + m*(m-1)*D))
            return value // 12

        # Otherwise the negative prefix sum is a polynomial in (z,L)
        # in the same scaled basis. Fuse its signs with the next
        # reflection, which changes just the odd powers of L.
        E, F = 3*gamma-beta-D, G-phi
        n, a, b, d = h, d, d-b+a-1, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            a, b, u, v = d-a, d-1-b, -1-u, -v
            A, B, C, H = alpha+gamma-beta, epsilon+G-3*phi, eta-I, gamma-D
            D, G, I, J = J, -I, G, -D
        else:
            A, B, C, H = beta-gamma-alpha, 3*phi-epsilon-G, I-eta, D-gamma
            D, G, I, J = -J, -I, -G, -D
        h = (a*(n-1) + b) // d
        width = n*(n-1)
        odd = 2*n-1
        t = width//2
        s = t*odd//3
        q = s*(3*width-1)//5
