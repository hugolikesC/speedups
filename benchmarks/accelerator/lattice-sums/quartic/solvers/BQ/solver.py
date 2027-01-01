"""Quartic floor sums by transposing the missing horizontal strips.

Only the ten terms divisible by y survive a transposition. Write their
polynomial in the following basis after scaling the requested sum by 12.

    P(x,y) = y (A + 2 B x + 6 C x² + 4 D x³)
           + y² (E + 6 F x + 6 G x²)
           + y³ (2 H + 4 I x) + J y⁴

For a nondecreasing residual g(x) with maximum h, first sum P at the
upper line u*x+v+h. For each z below h subtract the difference between
P at u*x+v+z+1 and at u*x+v+z on just those x with g(x) <= z. At every
position the differences telescope to leave P at u*x+v+g(x).

Taking a difference lowers the degree by one. Summing it on a prefix
restores that degree and gives zero at prefix length zero, so every new
term contains the length. The weights above keep that substitution exact
in integers. Each descent at least halves the denominator and carries
just ten coefficients with the same scale.
"""


def _pairs(n, t, s, slope, even, odd, A, B, C, D, E, F, G, H, I, J):
    """An exact half step gives two lines 2*y = slope*x + parity offset."""
    # Split the first four power sums by parity. We only need the fourth
    # power sum over both parities together, since its coefficient is shared.
    e = (n+1)//2
    e1 = e*(e-1)
    e2 = e1*(4*e-2)//3
    e3 = 2*e1*e1
    o, o1, o2, o3 = n-e, t-e1, s-e2, t*t-e3

    # Factor z out of 16*P(x,z/2) algebraically. Horner evaluation shares
    # the leading coefficients of every stage between the two lines.
    A, B, C, E, F, H = 8*A, 8*B, 8*C, 4*E, 4*F, 2*H
    m = slope
    lead = 2*I + m*J
    g = 4*G + m*lead
    k = 8*D + m*g
    value = k * (m*(s*(6*t-1)//5) + even*e3 + odd*o3)

    p = H + even*J
    q, r = E + even*p, F + m*p + even*lead
    value += ((A+even*q)*(m*e1+even*e) + (B+m*q+even*r)*(m*e2+even*e1)
              + (C+m*r+even*g)*(m*e3+even*e2))
    p = H + odd*J
    q, r = E + odd*p, F + m*p + odd*lead
    value += ((A+odd*q)*(m*o1+odd*o) + (B+m*q+odd*r)*(m*o2+odd*o1)
              + (C+m*r+odd*g)*(m*o3+odd*o2))
    return value // 16


def solve(n, a, b, d, c, lower):
    """Sum the fifteen monomials on x in range(n), y = (a*x+b)//d."""
    if not n:
        return 0
    x0, x1, A, x2, B, E, x3, C, F, H, x4, D, G, I, J = c
    quartic_y = D or G or I or J
    if n <= 5 and (n <= 2 or quartic_y):
        y = b // d
        value = x0 + y*(A + y*(E + y*(H + y*J)))
        if n == 1:
            return value
        y = (a+b) // d
        value += (x0 + x1 + x2 + x3 + x4 +
                  y*(A+B+C+D + y*(E+F+G + y*(H+I + y*J))))
        if n == 2:
            return value
        for x in range(2, n):
            y = (a*x+b)//d
            value += (x0 + x*(x1 + x*(x2 + x*(x3 + x*x4))) +
                      y*(A + x*(B + x*(C + x*D)) +
                         y*(E + x*(F + x*G) + y*(H + x*I + y*J))))
        return value

    if not quartic_y:
        if not x4:
            return lower(n, a, b, d, c[:10])
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        value = x4 * (s*(6*t-1)//5)
        if A or B or C or E or F or H:
            return value + lower(n, a, b, d, c[:10])
        return value + n*x0 + t*x1 + s*x2 + t*t*x3

    # Remove the five terms independent of y. The first four positive
    # power sums are t, s, t² and s*(6*t-1)/5.
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    value = n*x0 + t*x1 + s*x2 + t*t*x3
    if x4:
        value += x4 * (s*(6*t-1)//5)

    raw = True
    while True:
        if d == 1:
            u, v, h = a, b, 0
        else:
            u, a = divmod(a, d)
            v, b = divmod(b, d)
            if a + a > d:
                # Reflect y to -y, changing the sign of its odd powers.
                u, a, v, b = -u-1, d-a, -v, d-1-b
                A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
            h = (a*(n-1)+b)//d

        if not h or a+a == d:
            # Revert to ordinary monomial coefficients on the last edge.
            if not raw:
                B, C, D, F, G, H, I = 2*B, 6*C, 4*D, 6*F, 6*G, 2*H, 4*I
            if h:
                even = 2*v
                odd = even + (1 if b >= a else -1)
                value += _pairs(n, t, s, 2*u+1, even, odd,
                                A, B, C, D, E, F, G, H, I, J)
            elif u:
                # Substitute the affine line y = u*x+v into the polynomial
                # factor multiplying y, then sum its four weighted terms.
                fourth = s*(6*t-1)//5
                if not v:
                    value += u*(A*t + (B+u*E)*s + (C+u*(F+u*H))*t*t
                                + (D+u*(G+u*(I+u*J)))*fourth)
                else:
                    p, q = H+v*J, I+u*J
                    p, q, r = E+v*p, F+u*p+v*q, G+u*q
                    p, q, r, w = A+v*p, B+u*p+v*q, C+u*q+v*r, D+u*r
                    value += (p*(n*v+t*u) + q*(t*v+s*u) +
                              r*(s*v+t*t*u) + w*(t*t*v+fourth*u))
            elif v:
                value += v*(n*(A+v*(E+v*(H+v*J))) +
                            t*(B+v*(F+v*I)) + s*(C+v*G) + t*t*D)
            return value if raw else value // 12

        if raw:
            if not u and h == 1:
                # Exactly two horizontal runs. No scaled transform needed.
                cut = (d-b+a-1)//a
                t0 = cut*(cut-1)//2
                s0 = t0*(2*cut-1)//3
                if v:
                    value += v*(cut*(A+v*(E+v*(H+v*J))) +
                                t0*(B+v*(F+v*I)) + s0*(C+v*G) + t0*t0*D)
                r = v+1
                if r:
                    value += r*((n-cut)*(A+r*(E+r*(H+r*J))) +
                                (t-t0)*(B+r*(F+r*I)) +
                                (s-s0)*(C+r*G) + (t*t-t0*t0)*D)
                return value
            value *= 12
            A, B, C, D = 12*A, 6*B, 2*C, 3*D
            E, F, G, H, I, J = 12*E, 2*F, 2*G, 6*H, 3*I, 12*J
            raw = False

        # The current y is u*x + v + floor((a*x+b)/d) with 0 <= a <= d/2.
        # First sum P(x,u*x). The same partial products give the coefficients
        # of P(x,u*x+z) in positive powers of z, denoted by the suffix 1.
        if u:
            B1 = B + u*E
            C0, F1 = C + u*F, F + u*H
            C1 = C0 + u*F1
            D0, G0, I1 = D + u*G, G + u*I, I + u*J
            mid, G1 = D0 + u*G0, G0 + u*I1
            D1 = mid + u*G1
            value += u*(A*t + (B+B1)*s + (C+C0+C1)*(2*t*t) +
                        (D+D0+mid+D1)*(s*(6*t-1)//5))
        else:
            B1, C1, D1, F1, G1, I1 = B, C, D, F, G, I

        # Finish the upper edge by setting z to the largest residual height.
        r = v + h
        if r:
            value += r*(n*(A+r*(E+r*(2*H+r*J))) + 2*t*(B1+r*(3*F1+2*r*I1)) +
                        6*s*(C1+r*G1) + 4*t*t*D1)

        # For 0 <= z < h subtract the forward difference at u*x+v+z
        # on the prefix x < L(z) where floor((a*x+b)/d) <= z. Its form is
        # K + 2*(Lx*x + Lz*z) + 6*(Qx*x² + 2*Qm*x*z + Qz*z²)
        #   + 4*(D1*x³ + 3*G1*x²*z + 3*I1*x*z² + J*z³).
        if v:
            p = 2*v+1
            q = 2*v*(v+1)+1
            w = 3*q-1
            K = A + p*(E+q*J) + w*H
            Lx = B1 + 3*p*F1 + w*I1
            Qx = C1 + p*G1
            Lz = E + 3*p*H + w*J
            Qm, Qz = F1 + p*I1, H + p*J
        else:
            K = A + E + 2*H + J
            Lx, Qx = B1 + 3*F1 + 2*I1, C1 + G1
            Lz, Qm, Qz = E + 3*H + 2*J, F1 + I1, H + J

        intercept = d-b+a-1
        if h <= 3:
            # Evaluate the last one, two or three strip integrals in place.
            length = intercept // a
            pairs = length*(length-1)
            value -= length*K + pairs*(Lx + (2*length-1)*Qx + pairs*D1)
            if h >= 2:
                length = (intercept+d) // a
                pairs = length*(length-1)
                k = K + 2*Lz + 6*Qz + 4*J
                lin = Lx + 6*(Qm+I1)
                q = Qx + 2*G1
                value -= length*k + pairs*(lin + (2*length-1)*q + pairs*D1)
            if h == 3:
                length = (intercept+2*d) // a
                pairs = length*(length-1)
                k = K + 4*Lz + 24*Qz + 32*J
                lin = Lx + 12*(Qm+2*I1)
                q = Qx + 4*G1
                value -= length*k + pairs*(lin + (2*length-1)*q + pairs*D1)
            return value // 12

        # Insert the prefix sums of 1,x,x²,x³ and negate. As a polynomial
        # in (z,L) this has exactly the initial ten terms and scale.
        A, B, C, D = Lx-K-Qx, 3*Qm-Lz-G1, I1-Qz, -J
        E, F, G = 3*Qx-Lx-D1, G1-Qm, -I1
        H, I, J = D1-Qx, -G1, -D1

        # L(z) = ceil((d*(z+1)-b)/a). Positive h implies a > 0.
        n, a, b, d = h, d, intercept, a
        t = n*(n-1)//2
        s = t*(2*n-1)//3
