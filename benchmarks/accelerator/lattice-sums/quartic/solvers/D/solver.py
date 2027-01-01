"""Exact fourth-degree sums on a signed floor line.

Scale the polynomial by 12. Strip off the terms independent of y and
represent the rest as

    P = y(A + Bx + 3Cx² + 4Gx³) + y²(D + 3Ex + 6Hx²)
        + y³(F + 4Ix) + Jy⁴.

These factors make a shear y -> y+u*x a small triangular addition scheme.
After the shear, sum the top edge and subtract the strips below it. The
leading fourth-degree coefficients of the new polynomial are just the
negated reverse of (G,H,I,J). The lower degrees need one exact halving.

Each strip width is another floor line, with the denominator at most half
the previous one. The reduction takes O(log(d+1)) steps and constant space
in integer slots. When all fourth-degree terms except x⁴ vanish, only a
power sum needs to be added to the cubic callback.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
    if not (c[11] or c[12] or c[13] or c[14]):
        value = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1)//2
            value += c[10]*t*(2*n-1)*(6*t-1)//15
        return value

    p0, p1, A, p2, B, D, p3, C, E, F, p4, G, H, I, J = c
    if n <= 3:
        y = b // d
        value = p0 + y*(A + y*(D + y*(F + y*J)))
        y = (a+b) // d
        value += p0+p1+p2+p3+p4 + y*(A+B+C+G + y*(D+E+H + y*(F+I + y*J)))
        if n == 3:
            y = (2*a+b) // d
            value += (p0+2*p1+4*p2+8*p3+16*p4
                      + y*(A+2*B+4*C+8*G + y*(D+2*E+4*H + y*(F+2*I + y*J))))
        return value

    # t, s, t² and s*(6*t-1)/5 are the four power sums on [0,n).
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    cubes = t*t
    value = n*p0 + t*p1 + s*p2 + cubes*p3
    fourth = 0
    if p4:
        fourth = s*(6*t-1)//5
        value += p4*fourth

    first = True
    while True:
        if d == 1:
            u, v, height = a, b, 0
        else:
            u, a = divmod(a, d)
            v, b = divmod(b, d)
            if 2*a > d:
                # Negate y using -floor(t/d) = floor((d-1-t)/d).
                # Only the odd powers of y change sign.
                u, a, v, b = -u-1, d-a, -v, d-1-b
                A, B, C, F, G, I = -A, -B, -C, -F, -G, -I
            height = (a*(n-1) + b) // d
        if first:
            # An affine input needs no scaling or strips. Factor out
            # y=u*x+v and sum the remaining cubic against that line.
            if not height:
                if not u:
                    if not v:
                        return value
                    return value + v*(n*(A + v*(D + v*(F + v*J)))
                                      + t*(B + v*(E + v*I)) + s*(C + v*H) + cubes*G)
                if not fourth:
                    fourth = s*(6*t-1)//5
                if not v:
                    return value + u*(A*t + (B + u*D)*s + (C + u*(E + u*F))*cubes
                                      + (G + u*(H + u*(I + u*J)))*fourth)
                q0 = A + v*(D + v*(F + v*J))
                q1 = B + v*(E + v*I) + u*(D + v*(2*F + 3*v*J))
                q2 = C + v*H + u*(E + 2*v*I + u*(F + 3*v*J))
                q3 = G + u*(H + u*(I + u*J))
                return (value + q0*(v*n + u*t) + q1*(v*t + u*s)
                        + q2*(v*s + u*cubes) + q3*(v*cubes + u*fourth))

            A, B, C, D, E, F = 12*A, 12*B, 4*C, 12*D, 4*E, 12*F
            G, H, I, J = 3*G, 2*H, 3*I, 12*J
            value *= 12
            first = False
        if u:
            # Expand P(x, u*x + y). Successive partial sums also give
            # the pure x terms, which can be accumulated immediately.
            b1 = u*D
            c1, E = C + u*E, E + u*F
            c2 = c1 + u*E
            g1, h1, I = G + u*H, H + u*I, I + u*J
            g2, H = g1 + u*h1, h1 + u*I
            g3 = g2 + u*H
            if not fourth:
                fourth = s*(6*t-1)//5
            value += u*(A*t + (B+b1)*s + (C+c1+c2)*cubes
                        + (G+g1+g2+g3)*fourth)
            B, C, G = B + 2*b1, c2, g3

        # The residual floor increases from 0 to height.
        r = v + height
        if r:
            value += r*(n*(A + r*(D + r*(F + r*J)))
                        + t*(B + r*(3*E + 4*r*I))
                        + 3*s*(C + 2*r*H) + 4*G*cubes)
        if not height:
            return value // 12

        # Strip z omits the prefix x < L(z) where the residual floor
        # is at most z. The missing weight is the forward difference
        # P(x,v+z+1) - P(x,v+z), written as
        #   base + linear*z + 3*quad*z² + 4*J*z³
        #   + x*(m + 6*m1*z + 12*I*z²) + 3*x²*(q + 4*H*z) + 4*G*x³.
        odd = 2*v + 1
        pair = v*(v+1)
        triple = 3*pair + 1
        base = A + odd*(D + (2*pair+1)*J) + triple*F
        odd2, odd3, triple4 = 2*odd, 3*odd, 4*triple
        m = B + odd3*E + triple4*I
        q = C + odd2*H
        offset = d-b+a-1
        if height <= 2:
            length = offset // a
            tri = length*(length-1)//2
            missing = length*base + tri*(m + (2*length-1)*q + 4*tri*G)
            if height == 2:
                # Evaluate the other strip at v+1 directly.
                pair += 2*(v+1)
                odd += 2
                triple = 3*pair + 1
                base = A + odd*(D + (2*pair+1)*J) + triple*F
                m = B + 3*odd*E + 4*triple*I
                q = C + 2*odd*H
                length = (offset+d) // a
                tri = length*(length-1)//2
                missing += length*base + tri*(m + (2*length-1)*q + 4*tri*G)
            return (value - missing) // 12

        linear = 2*D + odd3*F + triple4*J
        quad = F + odd2*J
        m1 = E + odd2*I

        # Negate the sum of that difference on [0,L), collecting powers
        # of (z,L). The parity of m-q is that of B+E-C, initially even.
        # Shearing adds u*(1-u)*F modulo two. After this update the
        # parity is that of quad-linear, which is again even.
        half = (m-q)//2
        A, B, C = half-base, 3*m1-linear-2*H, 2*I-quad
        D, E, F = q-half-G, 2*H-m1, 2*G-q
        G, H, I, J = -J, -I, -H, -G

        # L(z) = ceil((d*(z+1)-b)/a). Positive height implies a > 0.
        n, a, b, d = height, d, offset, a
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        cubes = t*t
        fourth = 0
