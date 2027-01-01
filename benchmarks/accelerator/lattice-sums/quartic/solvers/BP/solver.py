"""Sum a quartic on a rounded line by removing one polynomial edge per step.

After stripping the pure x terms the state represents twelve times the
remaining polynomial, organized by row in increasing powers of y.

    y    (A + 2 B x + 3 C x² + 4 D x³)
    y²   (E + 3 F x + 6 G x²)
    y³   (H + 4 I x)
    y⁴    J

The multipliers make substitution of y+u*x a triangular array of additions
with multiplier u. The sums across its diagonals supply the new pure x
terms, which can be integrated and discarded immediately.

After normalization the actual ordinate is u*x+v+floor((a*x+b)/d),
with 0 <= a <= d/2 and 0 <= b < d. Charge the whole top edge u*x+v+h.
For each z from 0 to h-1, subtract the forward y difference at u*x+v+z
in just the prefix of length L = ceil((d*(z+1)-b)/a). This telescopes
exactly to the requested ordinate. Summing that cubic difference in x
gives the next quartic in z and L, again with no pure first-variable
terms. L is another floor line with denominator a, so each continuing
step at least halves the denominator. There are no data-dependent tables.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))

    t = n*(n-1)//2
    if not (c[11] or c[12] or c[13] or c[14]):
        if not c[10]:
            return lower(n, a, b, d, c[:10])
        fourth = t*(2*n-1)*(6*t-1)//15
        small = c[:10]
        return c[10]*fourth + (lower(n, a, b, d, small) if any(small) else 0)

    k0, k1, A, k2, B, E, k3, C, F, H, k4, D, G, I, J = c
    if n <= 3:
        # At x=0 and x=1 the powers of x require no multiplications.
        r, s = b//d, (a+b)//d
        value = 2*k0 + k1 + k2 + k3 + k4 + r*(A + r*(E + r*(H + r*J)))
        value += s*(A+B+C+D + s*(E+F+G + s*(H+I + s*J)))
        if n == 3:
            y = (2*a+b)//d
            value += k0 + 2*k1 + 4*k2 + 8*k3 + 16*k4
            value += y*(A+2*B+4*C+8*D + y*(E+2*F+4*G + y*(H+2*I + y*J)))
        return value

    # Share all four power sums between the input and the first shear.
    triple = t*(2*n-1)
    square, cube = triple//3, t*t
    fourth = square*(6*t-1)//5
    plain = k0*n + k1*t + k2*square + k3*cube + k4*fourth
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    h = (a*(n-1) + b)//d
    if not h or h == n-1:
        # Every residual step is 0 or 1. An extreme endpoint fixes every
        # step, so the full line is affine even for fractional input slopes.
        if h:
            u += 1
        if not u:
            return plain + v*(n*(A+v*(E+v*(H+v*J))) + t*(B+v*(F+v*I))
                              + square*(C+v*G) + cube*D)
        if not v:
            return plain + u*(A*t + (B+u*E)*square + (C+u*(F+u*H))*cube
                              + (D+u*(G+u*(I+u*J)))*fourth)
        # Substitute into the cubic after factoring out y.
        g0 = A + v*(E+v*(H+v*J))
        g1 = B + v*(F+v*I) + u*(E+v*(2*H+3*v*J))
        g2 = C + v*G + u*(F+2*v*I+u*(H+3*v*J))
        g3 = D + u*(G+u*(I+u*J))
        return (plain + g0*(v*n+u*t) + g1*(v*t+u*square)
                + g2*(v*square+u*cube) + g3*(v*cube+u*fourth))

    A, B, C, D = 12*A, 6*B, 4*C, 3*D
    E, F, G = 12*E, 4*F, 2*G
    H, I, J = 12*H, 3*I, 12*J
    answer = 0
    while True:
        if a+a > d:
            # Negate the exact integer ordinate and all odd y weights.
            u, a, v, b = -u-1, d-a, -v, d-1-b
            h = n-1-h
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I

        r = v+h
        if u:
            # For each degree build one triangular shear. For example
            # D3 = D + 3uG + 3u²I + u³J, while u*(D+D1+D2+D3)
            # is exactly the coefficient that no longer depends on y.
            B1 = B + u*E
            F1 = F + u*H
            C1 = C + u*F
            C2 = C1 + u*F1
            I1 = I + u*J
            G1 = G + u*I
            G2 = G1 + u*I1
            D1 = D + u*G
            D2 = D1 + u*G1
            D3 = D2 + u*G2
            answer += u*(A*t + (B+B1)*square + (C+C1+C2)*cube
                         + (D+D1+D2+D3)*fourth)
            B, C, D, F, G, I = B1, C2, D3, F1, G2, I1

        if r:
            answer += r*(n*(A+r*(E+r*(H+r*J))) + t*(2*B+r*(3*F+4*r*I))
                         + triple*(C+2*r*G) + 4*cube*D)
        if not h:
            return plain + answer//12

        # Difference at y=v+z, after the shear, grouped by powers of x.
        # delta = K + M*z + 3*V*z² + 4*J*z³
        #       + x*(L + 6*U*z + 12*I*z²) + 3*x²*(T + 4*G*z) + 4*x³*D
        odd = v+v+1
        product = v*(v+1)
        three = 3*product+1
        K = A + odd*(E+(2*product+1)*J) + three*H
        L = 2*B + 3*odd*F + 4*three*I
        T = C + 2*odd*G
        if h <= 2:
            # Integrate z = 0 directly, and z = 1 if present.
            width = (d-b+a-1)//a
            pairs = width*(width-1)//2
            answer -= width*K + pairs*(L + (2*width-1)*T + 4*pairs*D)
            if h == 1:
                return plain + answer//12

        M = 2*E + 3*odd*H + 4*three*J
        U = F + 2*odd*I
        V = H + 2*odd*J
        if h == 2:
            width = (2*d-b+a-1)//a
            pairs = width*(width-1)//2
            answer -= width*(K+M+3*V+4*J)
            answer -= pairs*(L+6*U+12*I + (2*width-1)*(T+4*G) + 4*pairs*D)
            return plain + answer//12

        # Insert the power sums over x < width, negate, and swap axes.
        # C,F,H start even and remain even under both the shear and this
        # update, so both half differences below are always exact.
        p = (L-T)//2
        q = (3*U-M)//2
        A, B, C, D, E, F, G, H, I, J = (
            p-K, q-G, 2*I-V, -J, T-p-D, 2*G-U, -I, 2*D-T, -G, -D)
        n, a, b, d = h, d, d-b+a-1, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a*(n-1)+b)//d
        t = n*(n-1)//2
        triple = t*(2*n-1)
        square, cube = triple//3, t*t
        fourth = square*(6*t-1)//5
