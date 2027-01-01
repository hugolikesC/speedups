"""Exact quartic sums by a polynomial shear and a discrete difference.

Normalize the rounded line to u*x + v + floor((a*x+b)/d), 0 <= 2a <= d
and 0 <= b < d, reflecting y and the odd powers when necessary. Let h be
the last floor value. Charge P(x,u*x+v+h) everywhere. For each 0 <= z < h the
excess includes P(x,u*x+v+z+1) - P(x,u*x+v+z) exactly on the prefix

    x < L(z) = floor((d*z + d-b+a-1)/a).

The difference is cubic, so its negative prefix sum is a quartic in z,L
with no terms independent of L. Reuse the same calculation for that new
polynomial and line. Each continuation at least halves the denominator.

The substitution y = u*x + w is done by Pascal addition on the homogeneous
parts. This shares products between the top edge and the strip polynomial
without evaluating either on an interpolation grid. In the strip loop the
weights encode 24 times an integer-valued polynomial. Taking a difference
and a prefix preserves integer values, so the ordinary binomial basis has
integer coefficients by forward differences. Each basis element of degree
k has denominator dividing k!, which divides 24. The extra factors used
below for mixed powers also divide their scaled coefficients, as follows
by expanding binom(x,i)*binom(y,j) for i+j <= 4.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    c0, c1, A, c2, B, E, c3, C, F, H, c4, D, G, I, J = c
    if n <= 2:
        r = b // d
        out = c0 + r * (A + r * (E + r * (H + r * J)))
        if n == 1:
            return out
        r = (a + b) // d
        return (out + c0 + c1 + c2 + c3 + c4
                + r * (A+B+C+D + r * (E+F+G + r * (H+I + r*J))))

    if not (D or G or I or J):
        if not c4:
            return lower(n, a, b, d, c[:10])
        t = n * (n-1) // 2
        s = t * (2*n-1) // 3
        out = c4 * (s * (6*t-1) // 5)
        if not (A or B or C or E or F or H):
            return out + n*c0 + t*c1 + s*c2 + t*t*c3
        return out + lower(n, a, b, d, c[:10])

    # Separate all terms in x alone. The first four sums of powers are
    # t, s, p and s*(6*t-1)/5.
    t = n * (n-1) // 2
    s = t * (2*n-1) // 3
    p = t * t
    out = n*c0 + t*c1 + s*c2 + p*c3
    if c4:
        out += c4 * (s * (6*t-1) // 5)

    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if a + a > d:
        u, a, v, b = -u-1, d-a, -v, d-1-b
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    h = (a*(n-1) + b) // d
    if not h:
        # The entire line is affine here. Horner substitution into P/y
        # avoids scaling or transforming the coefficients.
        if not u:
            if not v:
                return out
            return out + v * (n*(A + v*(E + v*(H + v*J)))
                              + t*(B + v*(F + v*I)) + s*(C + v*G) + p*D)
        h0, h1 = H + v*J, I + u*J
        e0, e1, e2 = E + v*h0, F + u*h0 + v*h1, G + u*h1
        return (out + (n*v + t*u)*(A + v*e0)
                + (t*v + s*u)*(B + u*e0 + v*e1)
                + (s*v + p*u)*(C + u*e1 + v*e2)
                + (p*v + (s*(6*t-1)//5)*u)*(D + u*e2))

    # Scaled polynomial
    # y*(A+2Bx+3Cx²+4Dx³) + y²*(E+3Fx+6Gx²) + y³*(H+4Ix) + Jy⁴.
    out *= 24
    A, B, C, D = 24*A, 12*B, 8*C, 6*D
    E, F, G, H, I, J = 24*E, 8*F, 4*G, 24*H, 6*I, 24*J
    while True:
        if u:
            # Pascal additions form the coefficients of w, w² and w³.
            # For example d3 = D + 3uG + 3u²I + u³J. The intermediate
            # values also give the pure x⁴ coefficient u*(D+d1+d2+d3).
            b1 = B + u*E
            f1 = F + u*H
            c1 = C + u*F
            c2 = c1 + u*f1
            i1 = I + u*J
            g1 = G + u*I
            g2 = g1 + u*i1
            d1 = D + u*G
            d2 = d1 + u*g1
            d3 = d2 + u*g2
            out += u * (t*A + s*(B+b1) + p*(C+c1+c2)
                        + (s*(6*t-1)//5)*(D+d1+d2+d3))
            B, C, D, F, G, I = b1, c2, d3, f1, g2, i1

        r = v + h
        if r:
            out += r * (n*(A + r*(E + r*(H + r*J)))
                        + t*(2*B + r*(3*F + 4*r*I))
                        + s*(3*C + 6*r*G) + 4*p*D)
        if not h:
            return out // 24

        # At w = v+z the forward difference in w is
        # q0 + q1*x + 3*q2*x² + 4*D*x³
        # + z*(r0 + 6*r1*x + 12*G*x²) + z²*(3*r2 + 12*I*x) + 4*J*z³.
        odd = 2*v + 1
        pair = v*(v+1)
        diff3 = 3*pair + 1
        twice, triple, four = 2*odd, 3*odd, 4*diff3
        q0 = A + odd*(E + (2*pair+1)*J) + diff3*H
        q1 = 2*B + triple*F + four*I
        q2 = C + twice*G
        if h <= 2:
            # At most two prefixes remain. Charge z=0 immediately.
            length = (d-b+a-1) // a
            pairs = length*(length-1) // 2
            out -= length*q0 + pairs*(q1 + (2*length-1)*q2 + 4*pairs*D)
            if h == 1:
                return out // 24
        r0 = 2*E + triple*H + four*J
        r1 = F + twice*I
        r2 = H + twice*J
        if h == 2:
            # At z=1 the three other coefficient rows simply add in.
            length = (2*d-b+a-1) // a
            pairs = length*(length-1) // 2
            out -= length*(q0+r0+3*r2+4*J)
            out -= pairs*(q1+6*r1+12*I + (2*length-1)*(q2+4*G) + 4*pairs*D)
            return out // 24

        # Negative prefix over x < L. In particular, the constant strip
        # contributes ((q1-q2)/2 - q0)*L through -D*L⁴.
        j = (q1-q2) // 2
        A, B, C, E, F, H = (j-q0, (3*r1-r0)//2-G, 2*I-r2,
                            q2-j-D, 2*G-r1, 2*D-q2)
        D, G, I, J = -J, -I, -G, -D

        n, a, b, d = h, d, d-b+a-1, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a + a > d:
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        h = (a*(n-1) + b) // d
        t = n * (n-1) // 2
        s = t * (2*n-1) // 3
        p = t * t
