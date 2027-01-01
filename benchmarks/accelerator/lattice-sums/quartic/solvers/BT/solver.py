"""Exact quartic sums by carrying a cubic difference through axis swaps.

Write P(x,y) = P(x,0) + sum(j < y, R(x,j)) starting at j=0, where
R(x,j) = P(x,j+1) - P(x,j). For negative y this is an oriented sum.
After stripping P(x,0) once, every swap just substitutes affine arguments
in R and swaps axes. There is no growing table of rational primitives.

Use y = u*x + v + sign*t(x), with t nondecreasing from zero to h. Start
by charging every column at t=h. Row z in [0,h) needs a correction on
the prefix where t(x) <= z. Its length L(z) is another rounded line.
Each correction is the sum over x < L(z) of -sign*R(x,u*x+w+sign*z),
with w=v for positive sign and w=v-1 for negative sign. This is exactly
the next cubic difference in coordinates (z,x). Each new denominator
is at most half its predecessor. Thus O(log(d+1)) integer operations
suffice with a fixed number of live integers.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    p, q, A, r2, B, D, r3, C, E, F, r4, G, H, I, J = c
    if n <= 3:
        y = b // d
        ans = p + y*(A + y*(D + y*(F + y*J)))
        if n == 1:
            return ans
        y = (a+b) // d
        ans += p+q+r2+r3+r4 + y*(A+B+C+G + y*(D+E+H + y*(F+I+y*J)))
        if n == 2:
            return ans
        y = (2*a+b) // d
        return (ans + p+2*q+4*r2+8*r3+16*r4 +
                y*(A+2*B+4*C+8*G + y*(D+2*E+4*H + y*(F+2*I+y*J))))

    if not (G or H or I or J) and lower is not None:
        if r4 and not (A or B or C or D or E or F):
            t = n*(n-1)//2
            k = t*(2*n-1)//3
            return p*n + q*t + r2*k + r3*(t*t) + r4*(k*(6*t-1)//5)
        ans = lower(n, a, b, d, c[:10])
        if r4:
            t = n*(n-1)//2
            ans += r4 * (t*(2*n-1)*(6*t-1)//15)
        return ans

    # Moments of x from zero through n-1. Charge the pure x terms once.
    t = n*(n-1)//2
    k = t*(2*n-1)//3
    cubes = t*t
    ans = p*n + q*t + r2*k + r3*cubes
    if r4:
        ans += r4 * (k*(6*t-1)//5)
    if not a:
        y = b//d
        return ans + y*(n*(A+y*(D+y*(F+y*J))) + t*(B+y*(E+y*I)) +
                        k*(C+y*H) + cubes*G)

    initial = True
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        reverse = 2*a > d
        if reverse:
            # -floor(m/d) = floor((d-1-m)/d) for every signed integer m.
            u += 1
            a, b = d-a, d-1-b
        h = (a*(n-1)+b)//d
        r = v-h if reverse else v+h
        w = v-1 if reverse else v

        # Top line Y=u*x+r. Multiplying by Y changes the moment of x^i
        # to r times that moment plus u times the next one.
        if u:
            m0 = n*r + t*u
            m1 = t*r + k*u
            m2 = k*r + cubes*u
            m3 = cubes*r + (k*(6*t-1)//5)*u

        if initial:
            # Direct Horner substitution in P avoids even computing the
            # cubic difference when the entire line is affine.
            if u:
                f, i = F+r*J, I+u*J
                g, e, j = D+r*f, E+r*i+u*f, H+u*i
                ans += ((A+r*g)*m0 + (B+u*g+r*e)*m1 +
                        (C+u*e+r*j)*m2 + (G+u*j)*m3)
            elif h == 1:
                # Two horizontal plateaus need just the moments before
                # the step and their complements, including a zero side.
                size = (d-b+a-1)//a
                pairs = size*(size-1)//2
                squares = pairs*(2*size-1)//3
                if v:
                    ans += v*(size*(A+v*(D+v*(F+v*J))) + pairs*(B+v*(E+v*I)) +
                              squares*(C+v*H) + pairs*pairs*G)
                if r:
                    ans += r*((n-size)*(A+r*(D+r*(F+r*J))) +
                              (t-pairs)*(B+r*(E+r*I)) + (k-squares)*(C+r*H) +
                              (cubes-pairs*pairs)*G)
                return ans
            elif r:
                ans += r*(n*(A+r*(D+r*(F+r*J))) + t*(B+r*(E+r*I)) +
                          k*(C+r*H) + cubes*G)
            if not h:
                return ans
            # From here on, R(x,j) = A+Bx+Cx²+Gx³ + j*(D+Ex+Hx²
            #                         + j*(F+Ix+jJ)).
            A, B, C = A+D+F+J, B+E+I, C+H
            D, E, H = 2*D+3*F+4*J, 2*E+3*I, 2*H
            F, I, J = 3*F+6*J, 3*I, 4*J
            ans *= 12
            initial = False
            if u:
                uj, uf = u*J, u*F
                i = I+3*uj
        else:
            # Every swapped slope has u >= 2. For R = R0 + j R1 +
            # j² R2 + j³ J, its primitive at Y times 12 is
            # Y*[12 R0 + (Y-1)*(6 R1 + (4Y-2) R2 + 3Y(Y-1) J)].
            uj = u*J
            uf = u*F
            i = I+3*uj
            s = r-1
            twice = 2*r-1
            g = 6*D + 2*twice*F + (3*r*s)*J
            e = 6*E + twice*(I+i) + 4*uf
            j = 6*H + u*(3*I+i)
            ans += ((12*A+s*g)*m0 + (12*B+u*g+s*e)*m1 +
                    (12*C+u*e+s*j)*m2 + (12*G+u*j)*m3)
            if not h:
                return ans//12

        # Substitute j <- j+u*x, then j <- j+w. The resulting rows are
        # (A, x1, x2, x3), (D, e, j), (F, i), (J) in ascending powers of x.
        if u:
            j = H+u*(I+i)
            x3 = G+u*(H+u*(I+uj))
            e = E+2*uf
            x2 = C+u*(E+uf)
            x1 = B+u*D
        else:
            x1, x2, x3, e, j, i = B, C, G, E, H, I
        if w:
            vj = w*J
            A += w*(D+w*(F+vj))
            x1 += w*(e+w*i)
            x2 += w*j
            D += w*(2*F+3*vj)
            e += 2*w*i
            F += 3*vj

        # t(x) <= z iff a*x < d*(z+1)-b, so L(z) = (d*z+offset)//a.
        offset = d-b+a-1
        if h <= 2:
            # Evaluate the final one or two prefixes without another swap.
            size = offset//a
            t = size*(size-1)//2
            tail = A*size + x1*t + x2*(t*(2*size-1)//3) + x3*(t*t)
            if h == 2:
                size = (offset+d)//a
                t = size*(size-1)//2
                if reverse:
                    A, x1, x2 = A+F-D-J, x1+i-e, x2-j
                else:
                    A, x1, x2 = A+F+D+J, x1+i+e, x2+j
                tail += A*size + x1*t + x2*(t*(2*size-1)//3) + x3*(t*t)
            return ans//12 + (tail if reverse else -tail)

        # Odd powers of z always change sign. Even powers change sign
        # only for an increasing residual. Transpose back into R.
        if reverse:
            B, C, G, D, E, H, F, I, J = -D, F, -J, x1, -e, i, x2, -j, x3
        else:
            A, B, C, G, D, E, H, F, I, J = -A, -D, -F, -J, -x1, -e, -i, -x2, -j, -x3
        n, a, b, d = h, d, offset, a
        t = n*(n-1)//2
        k = t*(2*n-1)//3
        cubes = t*t
