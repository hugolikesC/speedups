"""Exact quartic sums via signed finite differences and cubic strips.

Keep the residual weight as Q(x,j) = P(x,j+1) - P(x,j). This decreases
the degree to three. A shear, a shift and a swap transform the strip
coordinates using integer Pascal coefficients. Only the contribution of
an affine edge needs a discrete primitive. Multiplying that primitive by
12 clears the denominators for sums of 1, j, j squared and j cubed.
Each reduction at least halves both length and divisor. The solver
keeps a fixed number of integers and no history across requests.
"""


def solve(n, a, b, d, c, lower):
    """Sum P(x, floor((a*x+b)/d)) on 0 <= x < n in exact integers."""
    if n == 0:
        return 0
    if n == 1:
        y = b//d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
    if not (c[11] or c[12] or c[13] or c[14]) and lower is not None:
        result = lower(n, a, b, d, c[:10])
        if c[10]:
            pairs = n*(n-1)//2
            result += c[10] * (pairs*(2*n-1)*(6*pairs-1)//15)
        return result

    # The coefficient of y is cubic in x, that of y squared is quadratic,
    # and so on. Keep these rows separate for Horner evaluation.
    l0, l1, l2, l3 = c[2], c[4], c[7], c[11]
    q0, q1, q2 = c[5], c[8], c[12]
    r0, r1, top = c[9], c[13], c[14]
    if n <= 4:
        y = b//d
        result = c[0] + y*(l0 + y*(q0 + y*(r0 + y*top)))
        for x in range(1, n):
            y = (a*x + b)//d
            base = c[0] + x*(c[1] + x*(c[3] + x*(c[6] + x*c[10])))
            linear = l0 + x*(l1 + x*(l2 + x*l3))
            square = q0 + x*(q1 + x*q2)
            result += base + y*(linear + y*(square + y*(r0 + x*r1 + y*top)))
        return result

    # P(x,0) is paid once. All subsequent primitives vanish at y=0.
    s1 = n*(n-1)//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    s4 = s2*(6*s1-1)//5
    answer = c[0]*n + c[1]*s1 + c[3]*s2 + c[6]*s3 + c[10]*s4
    scale = 1
    while True:
        # y = p*x + v +/- t with nondecreasing t=floor((a*x+b)/d)
        # using the reduced a,b. For a large remainder use the identity
        # -floor(s/d) = floor((d-1-s)/d). Now 0 <= a <= d/2 and
        # 0 <= b < d, so t(n-1) <= n//2 even for signed original data.
        p, a = divmod(a, d)
        v, b = divmod(b, d)
        twice = a + a
        reverse = twice > d
        if reverse:
            p, a, b = p+1, d-a, d-1-b
        elif twice == d:
            # Exact half step. Let z = u*x+v, so y=floor(z/2).
            # Write 16 times the residual at z/2 as z*f, using the affine substitution
            # once. The odd z correction replaces z by z-1. This also
            # handles a half step reached deep in the strip recursion.
            u, v = 2*p+1, 2*v + (b >= a)
            w = v if scale == 1 else v-2
            m0, m1 = 2*r0 + v*top, 2*r1 + u*top
            t0 = 4*q0 + w*m0
            t1 = 4*q1 + u*m0 + w*m1
            t2 = 4*q2 + u*m1
            f0 = 8*l0 + w*t0
            f1 = 8*l1 + u*t0 + w*t1
            f2 = 8*l2 + u*t1 + w*t2
            f3 = 8*l3 + u*t2

            # Reuse the inner Horner values for g = f(z) - f(z-1).
            # Thus z*f(z) - (z-1)*f(z-1) = f(z) + (z-1)*g.
            w -= 1
            m0 += w*top
            m1 += u*top
            g0 = t0 + w*m0
            g1 = t1 + u*m0 + w*m1
            g2 = t2 + u*m1

            # The odd z positions have spacing two and mean mid.
            odd = v & 1
            count = (n+odd)//2
            mid = count-odd
            spread = count*count-1
            square = mid*mid
            o1 = count*mid
            o2 = count*(3*square+spread)//3
            o3 = o1*(square+spread)
            part = (f0*(u*s1 + v*n - count) + f1*(u*s2 + v*s1 - o1)
                    + f2*(u*s3 + v*s2 - o2) + f3*(u*s4 + v*s3 - o3))
            v -= 1
            part -= g0*(u*o1+v*count) + g1*(u*o2+v*o1) + g2*(u*o3+v*o2)
            return (answer + part//16)//scale

        height = (a*(n-1) + b)//d
        edge = v - height if reverse else v + height

        # Use t=height throughout as a baseline. Substituting y=p*x+edge
        # into the primitive divided by y gives a cubic in x. After the
        # first step the outer two Horner factors use y-1. All later
        # slopes p are positive because the previous divisor was halved.
        if p:
            w = edge if scale == 1 else edge-1
            m0 = r0 + edge*top
            m1 = r1 + p*top
            t0 = q0 + w*m0
            t1 = q1 + p*m0 + w*m1
            t2 = q2 + p*m1
            answer += (l0 + w*t0) * (p*s1 + edge*n)
            answer += (l1 + p*t0 + w*t1) * (p*s2 + edge*s1)
            answer += (l2 + p*t1 + w*t2) * (p*s3 + edge*s2)
            answer += (l3 + p*t2) * (p*s4 + edge*s3)
        elif edge:
            answer += edge * (n*(l0 + edge*(q0 + edge*(r0 + edge*top)))
                              + s1*(l1 + edge*(q1 + edge*r1))
                              + s2*(l2 + edge*q2) + s3*l3)
        if not height:
            return answer if scale == 1 else answer//scale

        if scale == 1:
            # Q = A + B*x + C*j + D*x² + E*x*j + F*j²
            #       + G*x³ + H*x²*j + I*x*j² + J*j³.
            A = l0 + q0 + r0 + top
            B = l1 + q1 + r1
            C = 2*q0 + 3*r0 + 4*top
            D = l2 + q2
            E = 2*q1 + 3*r1
            F = 3*r0 + 6*top
            G, H, I, J = l3, 2*q2, 3*r1, 4*top
            answer *= 12
            scale = 12

        # For 0 <= z < height, t <= z means a*x < d*(z+1)-b,
        # a prefix of length floor((d*z + d-b+a-1)/a). Telescoping
        # from the baseline requires subtracting Q(x,p*x+v+z) there.
        # On reversal add Q(x,p*x+v-1-z) there instead.
        # First translate Q's second argument by k, then shear by p*x.
        k = v-1 if reverse else v
        if k:
            kj = k*J
            f = F + kj
            A += k*(C + k*f)
            C += k*(2*f + kj)
            F += 3*kj
            ki = k*I
            B += k*(E + ki)
            E += 2*ki
            D += k*H
        if p:
            pj = p*J
            i = I + pj
            G += p*(H + p*i)
            pf = p*F
            D += p*(E + pf)
            B += p*C
            if height > 1:
                H += p*(2*i + pj)
                I += 3*pj
                E += 2*pf

        # Maintain scale * result = answer + 12 * residual. Flip both
        # scalars to subtract the correction without negating all of Q.
        if not reverse:
            answer, scale = -answer, -scale
        elif height > 1:
            C, E, H, J = -C, -E, -H, -J

        intercept = d-b+a-1
        if height <= 2:
            # Direct prefixes at z=0 and possibly z=1 finish the job.
            length = intercept//a
            pairs = length*(length-1)//2
            strip = A*length + B*pairs + D*(pairs*(2*length-1)//3) + G*pairs*pairs
            if height == 2:
                length = (intercept+d)//a
                pairs = length*(length-1)//2
                strip += ((A+C+F+J)*length + (B+E+I)*pairs
                          + (D+H)*(pairs*(2*length-1)//3) + G*pairs*pairs)
            return (answer + 12*strip)//scale

        # Swap the strip axes. If Q = U + V*j + W*j² + J*j³ then
        # 12 sum_{0 <= j < y} Q = y [12U + (y-1) (6V + 2W
        #                              + (y-1) (4W + 3J*y))].
        # Keeping the two factors y-1 avoids expanding the primitive.
        B, C = C, B
        D, F = F, D
        G, J = J, G
        H, I = I, H
        l0, l1, l2, l3 = 12*A, 12*B, 12*D, 12*G
        q0, q1, q2 = 6*C + 2*F, 6*E + 2*I, 6*H
        r0, r1, top = 4*F, 4*I, 3*J

        n, a, b, d = height, d, intercept, a
        s1 = n*(n-1)//2
        s2 = s1*(2*n-1)//3
        s3 = s1*s1
        s4 = s2*(6*s1-1)//5
