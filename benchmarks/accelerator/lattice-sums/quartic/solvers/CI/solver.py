"""Sum a quartic price over a signed floor line by subtracting strips.

After removing terms in x alone, keep the following polynomial (scaled by
12 once we need a strip). Rows are collected by powers of y.

    A*y   + B*x*y    + 3*C*x²*y + 4*D*x³*y
    E*y²  + 3*F*x*y² + 6*G*x²*y²
    H*y³  + 4*I*x*y³
    J*y⁴

Reflect y when necessary to write y = u*x + v + floor((a*x+b)/d) with
residual slope in [0, 1/2]. After summing the upper line, the correction is a sum
over missing strips. Taking a difference in y costs one degree, and a
prefix sum in x adds it back. The new polynomial vanishes at zero strip
length, so the same ten slots suffice. The binomial factors turn the
quartic update after shearing into a signed reversal.

The next length and divisor are both at most half the current values.
The quartic path uses a fixed number of integers and a logarithmic
number of reductions, with no stored plan.
"""


def _line(n, t, u, v, A, B, C, D, E, F, G, H, I, J):
    """Sum the y-dependent terms with raw coefficients and y = u*x+v."""
    if not u:
        if not v:
            return 0
        price = n*(A + v*(E + v*(H + v*J))) + t*(B + v*(F + v*I))
        if C or G:
            price += (C + v*G) * (t*(2*n-1)//3)
        if D:
            price += D*t*t
        return v*price

    # Horner evaluation of P/y at u*x+v, then weight by x^i*(u*x+v).
    s = t*(2*n-1)//3
    k = t*t
    z = s*(6*t-1)//5
    if not v:
        return u*(A*t + (B+u*E)*s + (C+u*(F+u*H))*k + (D+u*(G+u*(I+u*J)))*z)
    h0 = H + v*J
    h1 = I + u*J
    e0 = E + v*h0
    e1 = F + u*h0 + v*h1
    e2 = G + u*h1
    return ((A+v*e0)*(v*n+u*t) + (B+u*e0+v*e1)*(v*t+u*s)
            + (C+u*e1+v*e2)*(v*s+u*k) + (D+u*e2)*(v*k+u*z))


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    p0, p1, A, p2, B, E, p3, C, F, H, p4, D, G, I, J = c
    if n <= 3:
        y = b // d
        acc = p0 + y*(A + y*(E + y*(H + y*J)))
        if n == 1:
            return acc
        y = (a+b) // d
        acc += p0+p1+p2+p3+p4 + y*(A+B+C+D + y*(E+F+G + y*(H+I + y*J)))
        if n == 2:
            return acc
        y = (2*a+b) // d
        return (acc + p0 + 2*(p1 + 2*(p2 + 2*(p3+2*p4)))
                + y*(A + 2*(B + 2*(C+2*D))
                     + y*(E + 2*(F+2*G) + y*(H+2*I + y*J))))

    if not (D or G or I or J):
        acc = lower(n, a, b, d, c[:10])
        if p4:
            t = n*(n-1)//2
            acc += p4 * (t*(2*n-1)*(6*t-1)//15)
        return acc

    t = n*(n-1)//2
    acc = n*p0 + t*p1
    if p2 or p4:
        s = t*(2*n-1)//3
        acc += p2*s
        if p4:
            acc += p4 * (s*(6*t-1)//5)
    if p3:
        acc += p3*t*t

    scale = 1
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a+a > d:
            # Work in -y, using -floor(w/d) = floor((d-1-w)/d).
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        h = (a*(n-1)+b)//d
        if not h:
            if scale != 1:
                C, D, F, G, I = 3*C, 4*D, 3*F, 6*G, 4*I
            return (acc + _line(n, t, u, v, A, B, C, D, E, F, G, H, I, J)) // scale

        if scale == 1:
            if not u and h == 1 and (v == 0 or v == -1):
                # One of two horizontal plateaus vanishes from P.
                # The other is identically +1 on a suffix or -1 on a prefix.
                m = (d-b+a-1)//a
                tm = m*(m-1)//2
                if v:
                    return acc - ((A-E+H-J)*m + (B-F+I)*tm
                                  + (C-G)*(tm*(2*m-1)//3) + D*tm*tm)
                return (acc + (A+E+H+J)*(n-m) + (B+F+I)*(t-tm)
                        + (C+G)*((t*(2*n-1)-tm*(2*m-1))//3)
                        + D*(t-tm)*(t+tm))
            scale = 12
            acc *= 12
            A, B, C, D = 12*A, 12*B, 4*C, 3*D
            E, F, G, H, I, J = 12*E, 4*F, 2*G, 12*H, 3*I, 12*J

        # Sum the top edge y = u*x+r. Simultaneously shear P(x,u*x+z)
        # to get its terms in z for the strip difference below. Pure x
        # terms of the sheared polynomial disappear in that difference.
        r = v+h
        if u:
            ue = u*E
            uf = u*F
            ui = u*I
            f1 = F + u*H
            c1 = C + uf + u*f1
            i1 = I + u*J
            g1 = G + ui + u*i1
            d1 = D + u*(2*G + ui + g1)

            # Coefficients of the polynomial P/y evaluated at y = u*x+r.
            w0 = A + r*(E + r*(H + r*J))
            w1 = B + ue + r*(F + 2*f1 + r*(I + 3*i1))
            w2 = 2*C + uf + c1 + r*(3*(G+g1) + 2*ui)
            w3 = 3*D + d1 + u*(3*G + ui)
            s = t*(2*n-1)//3
            k = t*t
            acc += (w0*(r*n+u*t) + w1*(r*t+u*s) + w2*(r*s+u*k)
                    + w3*(r*k + u*(s*(6*t-1)//5)))
            B += 2*ue
            C, D, F, G, I = c1, d1, f1, g1, i1
        elif r:
            acc += r*(n*(A + r*(E + r*(H + r*J))) +
                      t*(B + r*(3*F + 4*r*I) + (2*n-1)*(C+2*r*G) + 4*t*D))

        # At height z, the top edge overcharged the prefix x < L(z),
        # where L(z) = floor((d*z+d-b+a-1)/a). Subtract the sum there
        # of P(x,v+z+1)-P(x,v+z) in the sheared coordinate.
        twice = 2*v+1
        pair = v*(v+1)
        diff = 3*pair+1
        const = A + twice*(E+(2*pair+1)*J) + diff*H
        linear = B + 3*twice*F + 4*diff*I
        quad = C + 2*twice*G
        if h <= 2:
            # Finish up to two strips without expanding the next polynomial.
            length = (d-b+a-1)//a
            pairs = length*(length-1)//2
            acc -= length*const + pairs*(linear + (2*length-1)*quad + 4*pairs*D)
            if h == 2:
                length = (2*d-b+a-1)//a
                pairs = length*(length-1)//2
                pair += twice+1
                twice += 2
                diff = 3*pair+1
                const = A + twice*(E+(2*pair+1)*J) + diff*H
                linear = B + 3*twice*F + 4*diff*I
                quad += 4*G
                acc -= length*const + pairs*(linear + (2*length-1)*quad + 4*pairs*D)
            return acc // 12

        # For general z the first three coefficients above gain
        # z*(2*E+3*twice*H+4*diff*J) + 3*z²*(H+2*twice*J) + 4*z³*J,
        # 6*z*(F+2*twice*I) + 12*z²*I, and 4*z*G (before the factor 3).
        # Sum powers of x to L-1 and collect the negative result in (z,L).
        # B+F-C is even initially and stays even after both updates, so
        # linear-quad is even as well. This is the only coefficient division.
        half = (linear-quad)//2
        f = F + 2*twice*I
        A = half-const
        B = 3*(f-twice*H) - 2*(E+G) - 4*diff*J
        C = 2*(I-twice*J) - H
        E = quad-half-D
        F = 2*G-f
        H = 2*D-quad
        D, G, I, J = -J, -I, -G, -D

        # h > 0 guarantees a > 0. The next denominator is at most d/2.
        n, a, b, d = h, d, d-b+a-1, a
        t = n*(n-1)//2
