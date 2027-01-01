"""Exact quartics on a rounded line using a scaled power basis.

First sum the pure x terms. For the rest the loop stores the polynomial
P in units of 1/12, with the following coefficient convention.

    P = y*(A + B*x + 3*C*x² + 4*D*x³
           + y*(E + 3*F*x + 3*G*x² + y*(H + 2*I*x + J*y)))

For y = u*x + v + floor((a*x+b)/d), take the whole affine upper edge
with the last floor value h. Subtract the strips z = 0,...,h-1 between
that edge and the actual line. Each strip ends at the first x where
the residual floor exceeds z. The next polynomial, in the coordinates
(z,L), is the negative sum over 0 <= x < L of the forward difference
of P in y at y = u*x + v + z. Using the actual strip length for L
therefore corrects every stop once per missing level.

The difference starts with coefficients divisible by 12. This property
survives since differencing a strip prefix recovers its summand, with
integer substitution, swapped coordinates and a minus sign. Reflection
also preserves divisibility. Thus integrating the cubic differences needs
only exact shifts in the chosen basis. There is one final division by 12.

Each nonterminal step at least halves the divisor. The loop keeps a fixed
number of integers and never materializes a table of mixed moments.
"""


def _affine(n, u, r, c):
    """Collapse a line with no residual steps, using unscaled weights."""
    a, b, A, f, B, E, g, C, F, H, k, D, G, I, J = c
    t = n*(n-1) // 2
    if not u:
        if r:
            a += r*(A+r*(E+r*(H+r*J)))
            b += r*(B+r*(F+r*I))
            f += r*(C+r*G)
            g += r*D
    elif not r:
        b += u*A
        f += u*(B+u*E)
        g += u*(C+u*(F+u*H))
        k += u*(D+u*(G+u*(I+u*J)))
    else:
        # Horner substitution of y = u*x+r from the highest y power.
        H += r*J
        I += u*J
        E += r*H
        F += u*H + r*I
        G += u*I
        A += r*E
        B += u*E + r*F
        C += u*F + r*G
        D += u*G
        a += r*A
        b += u*A + r*B
        f += u*B + r*C
        g += u*C + r*D
        k += u*D
    result = n*a + t*b
    if f or k:
        s = t*(2*n-1) // 3
        result += f*s
        if k:
            result += k*(s*(6*t-1) // 5)
    return result + g*t*t if g else result


def solve(n, a, b, d, c, lower):
    """Sum the 15 graded monomials with x preceding y at each degree."""
    if not n:
        return 0
    if n <= 3:
        y = b // d
        result = c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
        if n == 1:
            return result
        y = (a+b) // d
        result += (c[0]+c[1]+c[3]+c[6]+c[10]
                   + y*(c[2]+c[4]+c[7]+c[11]
                   + y*(c[5]+c[8]+c[12] + y*(c[9]+c[13]+y*c[14]))))
        if n == 3:
            y = (2*a+b) // d
            result += (c[0]+2*c[1]+4*c[3]+8*c[6]+16*c[10]
                       + y*(c[2]+2*c[4]+4*c[7]+8*c[11]
                       + y*(c[5]+2*c[8]+4*c[12] + y*(c[9]+2*c[13]+y*c[14]))))
        return result
    if not (c[11] or c[12] or c[13] or c[14]):
        result = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1) // 2
            result += c[10]*(t*(2*n-1)*(6*t-1) // 15)
        return result

    # Choose the nearest integral slope. An overshoot subtracts an
    # increasing floor, since -floor(w/d) = floor((d-1-w)/d).
    if d == 1:
        return _affine(n, a, b, c)
    u, a = divmod(a, d)
    if not a:
        return _affine(n, u, b // d, c)
    v, b = divmod(b, d)
    flip = 2*a > d
    if flip:
        u, a, b = u+1, d-a, d-1-b
    h = (a*(n-1) + b) // d
    if not h:
        return _affine(n, u, v, c)

    t = n*(n-1) // 2
    result = n*c[0] + t*c[1]
    if c[3] or c[10]:
        s = t*(2*n-1) // 3
        result += c[3]*s
        if c[10]:
            result += c[10]*(s*(6*t-1) // 5)
    if c[6]:
        result += c[6]*t*t
    result *= 12
    if flip:
        u, v = -u, -v
        A, B, C, D = -12*c[2], -12*c[4], -4*c[7], -3*c[11]
        H, I = -12*c[9], -6*c[13]
    else:
        A, B, C, D = 12*c[2], 12*c[4], 4*c[7], 3*c[11]
        H, I = 12*c[9], 6*c[13]
    E, F, G = 12*c[5], 4*c[8], 4*c[12]
    J = 12*c[14]

    while True:
        # Sum (u*x+r) times the cubic left after factoring out y.
        # The sums of x, x², x³, x⁴ are t, s, z and s*(6*t-1)/5.
        r = v+h
        if u:
            s = t*(2*n-1) // 3
            z = t*t
            slope = u*J
            h0, h1 = H+r*J, 2*I+slope
            e0, e1, e2 = E+r*h0, 3*F+u*h0+r*h1, 3*G+u*h1
            p0, p1 = A+r*e0, B+u*e0+r*e1
            p2, p3 = 3*C+u*e1+r*e2, 4*D+u*e2
            result += (p0*(r*n+u*t) + p1*(r*t+u*s) + p2*(r*s+u*z)
                       + p3*(r*z+u*(s*(6*t-1) // 5)))
        elif r:
            result += r*(n*(A+r*(E+r*(H+r*J)))
                         + t*(B+r*(3*F+2*r*I)+(2*n-1)*(C+r*G)+4*t*D))
        if not h:
            return result // 12

        # The strip difference in x,z has coefficients
        #   a0 + 2*b0*x + 3*c0*x² + 4*d0*x³
        #   + z*(e + 6*f*x + 6*g*x² + z*(3*j + 6*i*x + 4*J*z)).
        # Reuse the upper edge's leading coefficients for the x³ term.
        # Forward differences of v², v³ and v⁴ are respectively
        # twice, third and twice*(2*prod+1).
        twice = 2*v+1
        prod = v*(v+1)
        third = 3*prod+1
        a0 = A + twice*(E+(2*prod+1)*J) + third*H
        e = 2*E + 3*twice*H + 4*third*J
        j = H + 2*twice*J
        b0 = (B + 3*twice*F + 2*third*I + u*e) >> 1
        f = F + twice*I
        c0 = C + twice*G
        if u:
            uj = u*j
            c0 += u*(2*f+uj)
            f += uj
            i = I + 2*slope
            g = G + u*(I+i)
            # 4*d0 = 4*D + u*(6*G + u*(6*I + 4*u*J)).
            d0 = (p3 + u*(e2+g-G)) >> 2
        else:
            d0, g, i = D, G, I

        intercept = d-b+a-1
        if h <= 2:
            # Finish the last one or two strips without a new reduction.
            length = intercept // a
            pairs = length*(length-1) // 2
            tail = length*a0 + pairs*(2*b0+(2*length-1)*c0+4*pairs*d0)
            if h == 2:
                length = (intercept+d) // a
                pairs = length*(length-1) // 2
                tail += (length*(a0+e+3*j+4*J)
                         + pairs*(2*b0+6*(f+i)+(2*length-1)*(c0+2*g)+4*pairs*d0))
            return (result-tail) // 12

        # The next length at z is ceil((d*(z+1)-b)/a).
        n, d, a, b = h, a, d, intercept
        t = n*(n-1) // 2
        u, a = divmod(a, d)
        v, b = divmod(b, d)

        # Integrate each x power to the strip length, then swap axes.
        # Fold the next reflection into the signs on odd powers of y.
        half = c0 >> 1
        E, F, G = 3*half-b0-d0, g-f, -i
        if 2*a > d:
            u, v, a, b = -u-1, -v, d-a, d-1-b
            A, B, C, D = a0-b0+half, e+g-3*f, j-i, J
            H, I = c0-2*d0, g
        else:
            A, B, C, D = b0-a0-half, 3*f-e-g, i-j, -J
            H, I = 2*d0-c0, -g
        J = -d0
        h = (a*(n-1) + b) // d
