"""Sum a quartic along a signed floor line by horizontal strips.

Take the nearest integer slope and reflect the dependent coordinate when
needed. The residual line has slope in [0, 1/2]. Replace that line by its
top level and subtract the missing increments below it. Each horizontal
strip is a prefix whose length follows a new floor line. The polynomial
for this next sum is quartic again, with no term independent of the length.
Both the denominator and the number of positions drop by at least half.
The loop uses O(log(min(n,d)+1)) arithmetic operations and constant space
in integer variables.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    c0, c1, A, c3, B, E, c6, C, F, H, c10, D, G, I, J = c
    if n == 1:
        y = b // d
        return c0 + y * (A + y * (E + y * (H + y*J)))
    if not (D or G or I or J):
        if not c10:
            return lower(n, a, b, d, c[:10])
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        x4 = c10 * (s*(6*t-1)//5)
        if A or B or C or E or F or H:
            return x4 + lower(n, a, b, d, c[:10])
        return x4 + n*c0 + t*c1 + s*c3 + t*t*c6

    if n <= 3:
        y = b // d
        value = c0 + y * (A + y * (E + y * (H + y*J)))
        y = (a+b) // d
        value += c0+c1+c3+c6+c10 + y*(A+B+C+D + y*(E+F+G + y*(H+I+y*J)))
        if n == 3:
            y = (2*a+b) // d
            value += c0 + 2*c1 + 4*c3 + 8*c6 + 16*c10
            value += y*(A+2*B+4*C+8*D + y*(E+2*F+4*G + y*(H+2*I+y*J)))
        return value

    # Power sums of x, x^2, x^3 and x^4. The pure x terms occur only here.
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    p = t*t
    answer = n*c0 + t*c1 + s*c3 + p*c6
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if 2*a > d:
        # -floor(z/d) = floor((d-1-z)/d). Negate odd powers of y.
        u, a, v, b = -u-1, d-a, -v, d-1-b
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    h = (a*(n-1)+b)//d
    if u or c10:
        w = s*(6*t-1)//5
        if c10:
            answer += c10*w
    if not h:
        # Exactly y = u*x + v. Sum y times a cubic without scaling.
        if not u:
            if not v:
                return answer
            return answer + v*(n*(A+v*(E+v*(H+v*J))) + t*(B+v*(F+v*I))
                               + s*(C+v*G) + p*D)
        if not v:
            return answer + u*(t*A + s*(B+u*E) + p*(C+u*(F+u*H))
                               + w*(D+u*(G+u*(I+u*J))))
        k0 = A + v*(E+v*(H+v*J))
        k1 = B + u*E + v*(F+2*u*H+v*(I+3*u*J))
        k2 = C + u*(F+u*H) + v*(G+u*(2*I+3*u*J))
        k3 = D + u*(G+u*(I+u*J))
        return (answer + (v*n+u*t)*k0 + (v*t+u*s)*k1
                + (v*s+u*p)*k2 + (v*p+u*w)*k3)
    if h == 1 and not u:
        # Two horizontal runs. Either level can be zero.
        cut = (d-b+a-1)//a
        t0 = cut*(cut-1)//2
        s0 = t0*(2*cut-1)//3
        p0 = t0*t0
        if v:
            answer += v*(cut*(A+v*(E+v*(H+v*J))) + t0*(B+v*(F+v*I))
                         + s0*(C+v*G) + p0*D)
        r = v+1
        if r:
            answer += r*((n-cut)*(A+r*(E+r*(H+r*J))) + (t-t0)*(B+r*(F+r*I))
                         + (s-s0)*(C+r*G) + (p-p0)*D)
        return answer

    # Store the entire problem in units of 1/24. The polynomial is now
    # y*(A+2Bx+6Cx²+4Dx³ + y*(E+6Fx+6Gx² + y*(2H+4Ix+Jy))).
    # These factors make every subsequent coefficient update integral.
    answer *= 24
    A, B, C, D = 24*A, 12*B, 4*C, 6*D
    E, F, G = 24*E, 4*F, 4*G
    H, I, J = 12*H, 6*I, 24*J

    while True:
        if u:
            # Shear P(x,y) to P(x,u*x+y). Sum the independent part
            # P(x,u*x) immediately and retain the positive powers of y.
            ue, uh, uj = u*E, u*H, u*J
            answer += u*(t*A + s*(2*B+ue) + 2*p*(3*C+u*(3*F+uh))
                         + w*(4*D+u*(6*G+u*(4*I+uj))))
            B += ue
            C += u*(2*F+uh)
            D += u*(3*G+u*(3*I+uj))
            F += uh
            G += u*(2*I+uj)
            I += uj

        # The top boundary of the sheared problem is horizontal. For
        # 0 <= z < h the increment above v+z is missing exactly when
        # a*x+b < d*(z+1), a prefix of length floor((d*z+d-b+a-1)/a).
        r = v+h
        if r:
            answer += r*(n*(A+r*(E+r*(2*H+r*J))) + 2*t*(B+r*(3*F+2*r*I))
                         + 6*s*(C+r*G) + 4*p*D)
        if not h:
            return answer // 24

        # At level v+z the forward difference in y is
        # f+2gx+6kx²+4Dx³ + z*(2q+12mx+12Gx²)
        #                   + z²*(6j+12Ix) + 4Jz³.
        twice = 2*v+1
        pairs = v*(v+1)
        six = 6*pairs+2
        f = A + twice*(E+(2*pairs+1)*J) + six*H
        g = B + 3*twice*F + six*I
        k = C + twice*G
        intercept = d-b+a-1
        if h <= 2:
            # Sum the cubic difference for z = 0, then z = 1 if present.
            length = intercept // a
            t = length*(length-1)//2
            answer -= length*f + 2*t*(g+(2*length-1)*k+2*t*D)
            if h == 2:
                twice += 2
                pairs += twice-1
                six = 6*pairs+2
                f = A + twice*(E+(2*pairs+1)*J) + six*H
                g = B + 3*twice*F + six*I
                k = C + twice*G
                length = (intercept+d) // a
                t = length*(length-1)//2
                answer -= length*f + 2*t*(g+(2*length-1)*k+2*t*D)
            return answer // 24
        q = E + 3*twice*H + six*J
        m = F + twice*I
        j = H + twice*J

        # Subtract the difference for x < L = floor((d*z+intercept)/a).
        # Summing 1,x,x²,x³ through L-1 and collecting powers of (z,L)
        # gives the same coefficient convention with the sign included.
        A, B, C, D, E, F, G, H, I, J = (
            g-k-f, 3*m-G-q, I-j, -J, 3*k-g-D, G-m, -I, D-k, -G, -D
        )
        n = h
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        p = t*t
        w = s*(6*t-1)//5
        u, rem = divmod(d, a)
        a, d = rem, a
        v, b = divmod(intercept, d)
        if 2*a > d:
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        h = (a*(n-1)+b)//d
