"""Quartic sums by transporting a cubic difference across lattice strips.

Use Q(x,j) = P(x,j+1) - P(x,j). For y >= 0, P(x,y)-P(x,0) sums Q
over 0 <= j < y. For y < 0 it subtracts Q over y <= j < 0.
Cutting and transposing these strips changes only the coordinates of Q.
Its ten integer coefficients never need a rational basis or interpolation.
"""


def solve(n, a, b, d, c, lower):
    """Sum P(x, (a*x+b)//d) for 0 <= x < n, by total degree then y power."""
    if not n:
        return 0
    if not (c[11] or c[12] or c[13] or c[14]) and lower is not None:
        ans = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1)
            ans += c[10]*(t*(2*n-1)*(3*t-1)//30)
        return ans

    c0, c1, A, c3, B, C, c6, D, E, F, c10, G, H, I, J = c
    # For the first few positions a direct Horner evaluation is smaller
    # than setting up the strip calculation.
    if n <= 4:
        ans = 0
        for x in range(n):
            y = (a*x + b)//d
            ans += (c0 + x*(c1+x*(c3+x*(c6+x*c10)))
                    + y*(A+x*(B+x*(D+x*G))
                         + y*(C+x*(E+x*H) + y*(F+x*I+y*J))))
        return ans

    s1 = n*(n-1)//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    ans = n*c0 + c1*s1 + c3*s2 + c6*s3

    # Start with P(x,y)-P(x,0) = y times a cubic in x and y.
    # After the first edge the same slots hold the ten terms of Q in
    # the order 1, x, j, x², xj, j², x³, x²j, xj², j³. Scale only the
    # accumulator by 12 for these strips, avoiding repeated division.
    initial = True
    linear_y = not (C or E or F or H or I or J)
    negate = False
    while True:
        p, r = divmod(a, d)
        v, s = divmod(b, d)
        reverse = 2*r > d
        if reverse:
            p += 1
            r, s = d-r, d-1-s
        # y = p*x + v +/- z, with z = floor((r*x+s)/d).
        # Complete all columns to z=h. Their signed edge is p*x+w.
        h = (r*(n-1)+s)//d
        w = v-h if reverse else v+h
        if p or (initial and c10):
            s4 = s2*(6*s1-1)//5
            if initial and c10:
                ans += c10*s4
        if p:
            # M_i sums x**i times the signed column height W=p*x+w.
            m0 = p*s1 + w*n
            m1 = p*s2 + w*s1
            m2 = p*s3 + w*s2
            m3 = p*s4 + w*s3
            if initial:
                # Direct powers of W for the original quartic.
                ans += A*m0 + B*m1 + D*m2 + G*m3
                if not linear_y:
                    t0 = p*m1 + w*m0
                    t1 = p*m2 + w*m1
                    t2 = p*m3 + w*m2
                    ans += C*t0 + E*t1 + H*t2
                    if F or I or J:
                        u0 = p*t1 + w*t0
                        u1 = p*t2 + w*t1
                        ans += F*u0 + I*u1
                        if J:
                            ans += J*(p*u1 + w*u0)
            else:
                # T=W(W-1), U=(W-1)T. The signed sums of j, j² and j³
                # are T/2, (2U+T)/6 and W*U/4, even when W is negative.
                k = w-1
                t0 = p*m1 + k*m0
                t1 = p*m2 + k*m1
                t2 = p*m3 + k*m2
                u0 = p*t1 + k*t0
                u1 = p*t2 + k*t1
                ans += (12*(A*m0 + B*m1 + D*m2 + G*m3)
                        + 6*(C*t0 + E*t1 + H*t2)
                        + 2*(F*(2*u0+t0) + I*(2*u1+t1))
                        + 3*J*(p*u1+w*u0))
        elif w:
            # Only the first edge can have slope zero. All subsequent
            # slopes are quotients with the old divisor at least 2*r.
            g0 = n*A + s1*B + s2*D + s3*G
            g1 = n*C + s1*E + s2*H
            g2 = n*F + s1*I
            ans += w*(g0+w*(g1+w*(g2+w*n*J)))
        if not h:
            if initial:
                return ans
            break

        if initial:
            if not p and h == 1:
                # Two plateaus. Correct the first using P(x,v)-P(x,w).
                length = (d-s+r-1)//r
                t = length*(length-1)//2
                t2 = t*(2*length-1)//3
                both = v + w
                squares = v*v + w*w
                gap = (length*A + t*B + t2*D + t*t*G
                       + both*(length*C + t*E + t2*H)
                       + (squares+v*w)*(length*F + t*I)
                       + both*squares*length*J)
                return ans + (v-w)*gap
            # Unrolled forward difference in y. All later steps preserve
            # cubic strip weights, so this conversion is performed once.
            ans *= 12
            if not linear_y:
                A, B, C = A+C+F+J, B+E+I, 2*C+3*F+4*J
                D, E, F = D+H, 2*E+3*I, 3*F+6*J
                H, I, J = 2*H, 3*I, 4*J
            initial = False

        # Correct the edge for levels k=z,...,h-1. Subtract Q(x,p*x+v+k)
        # for a rising residual or add Q(x,p*x+v-1-k) for a falling one.
        # Translate j by the offset, then shear it by p*x.
        shift = v-1 if reverse else v
        if shift and not linear_y:
            sj = shift*J
            si = shift*I
            A += shift*(C+shift*(F+sj))
            B += shift*(E+si)
            C += shift*(2*F+3*sj)
            D += shift*H
            E += 2*si
            F += 3*sj
        if p and not linear_y:
            pj = p*J
            pf = p*F
            B += p*C
            D += p*(E+pf)
            G += p*(H+p*(I+pj))
            if h > 1:
                E += 2*pf
                H += p*(2*I+3*pj)
                I += 3*pj

        # At fixed k, z <= k holds on a prefix of length
        # floor((d*k+d-s+r-1)/r). For one or two remaining rows sum
        # their cubics directly. The second uses j = -1 or +1 after
        # the translation and shear. The factors include our scale of 12.
        intercept = d-s+r-1
        if h <= 2:
            length = intercept//r
            pairs = length*(length-1)//2
            tail = 12*(length*A + pairs*(B+pairs*G)) + 4*pairs*(2*length-1)*D
            if h == 2:
                if reverse:
                    A, B, D = A+F-C-J, B+I-E, D-H
                else:
                    A, B, D = A+F+C+J, B+I+E, D+H
                length = (d+intercept)//r
                pairs = length*(length-1)//2
                tail += 12*(length*A + pairs*(B+pairs*G)) + 4*pairs*(2*length-1)*D
            ans = ans+tail if reverse else ans-tail
            break

        # Swap the two axes. On reversal the new x is substituted as -x.
        # Otherwise negate the accumulator and final sign together instead
        # of changing every coefficient of the next weight.
        linear_y = False
        if reverse:
            B, C, D, E, F, G, H, I, J = -C, B, F, -E, D, -J, I, -H, G
        else:
            ans = -ans
            negate = not negate
            B, C, D, F, G, H, I, J = C, B, F, D, J, I, H, G

        # Positive h implies 0 < r <= d/2, hence logarithmic depth.
        n, a, b, d = h, d, intercept, r
        s1 = n*(n-1)//2
        s2 = s1*(2*n-1)//3
        s3 = s1*s1

    return (-ans if negate else ans)//12
