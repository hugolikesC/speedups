"""Quartic sums by shifting and transposing horizontal strips.

Each step updates one polynomial and removes an integer shear.
The residual slope is in [0, 1/2], so both dimensions shrink. The
working state has constant length and the reduction count is logarithmic.
One or two remaining levels are handled directly. Reduced denominators
one and two use closed forms. An integral inverse slope also ends the loop.
"""


def _edge(n, u, r, A, B, C, D, E, F, G, H, I, J):
    """Sum the unscaled polynomial at y=u*x+r.

    P = y*(A+Bx+Cx²+Dx³ + y*(E+Fx+Gx² + y*(H+Ix+Jy))).
    """
    if not u:
        if not r:
            return 0
        t = n*(n-1)//2
        return r * (n*(A+r*(E+r*(H+r*J))) + t*(B+r*(F+r*I))
                    + t*(2*n-1)//3*(C+r*G) + t*t*D)

    # Expand only the cubic factor. Each resulting x**j is multiplied by
    # u*S[j+1]+r*S[j], using S[j] = sum of the first n j-th powers.
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    m = t*t
    if not r:
        q = B + u*E
        w = C + u*(F+u*H)
        z = D + u*(G+u*(I+u*J))
        return u*(A*t + q*s + w*m + z*(s*(6*t-1)//5))
    p = A + r*(E+r*(H+r*J))
    q = B + r*(F+r*I) + u*(E+r*(2*H+3*r*J))
    w = C + r*G + u*(F+2*r*I+u*(H+3*r*J))
    z = D + u*(G+u*(I+u*J))
    result = p*(u*t+r*n) + q*(u*s+r*t) + w*(u*m+r*s)
    if z:
        result += z*(u*(s*(6*t-1)//5)+r*m)
    return result


def _pairs(n, slope, offset, shift, A, B, C, D, E, F, G, H, I, J):
    """Reduced denominator two. Fold adjacent positions into one affine sum.

    At positions 2i and 2i+1 the levels are Y=slope*i+offset and Y+shift.
    Translate the odd polynomial by (1, shift), then add the even one
    and substitute x=2i. The term free of Y is summed separately.
    """
    m = n//2
    value = 0
    if n & 1:
        # The last even position has no partner.
        x = n-1
        y = slope*m + offset
        value = y*(A+x*(B+x*(C+x*D)) + y*(E+x*(F+x*G) + y*(H+x*I+y*J)))

    p, q, r = A+B+C+D, B+2*C+3*D, C+3*D
    s, t, h = E+F+G, F+2*G, H+I
    if shift:
        w = shift
        pairs = m*(m-1)
        value += w*(m*(p+w*(s+w*(h+w*J))) + pairs*(q+w*(t+w*I))
                    + 2*pairs*(2*m-1)//3*(r+w*G) + 2*pairs*pairs*D)
        p += w*(2*s+w*(3*h+4*w*J))
        q += w*(2*t+3*w*I)
        r += 2*w*G
        s += 3*w*(h+2*w*J)
        t += 3*w*I
        h += 4*w*J
    return value + _edge(m, slope, offset, A+p, 2*(B+q), 4*(C+r), 16*D,
                         E+s, 2*(F+t), 8*G, H+h, 4*I, 2*J)


def solve(n, a, b, d, c, lower):
    """Sum c in increasing total degree, then increasing power of y."""
    if not n:
        return 0
    k0, k1, A, k2, B, E, k3, C, F, H, k4, D, G, I, J = c
    if n <= 3:
        y = b//d
        value = k0 + y*(A+y*(E+y*(H+y*J)))
        if n == 1:
            return value
        y = (a+b)//d
        value += k0+k1+k2+k3+k4 + y*(A+B+C+D+y*(E+F+G+y*(H+I+y*J)))
        if n == 2:
            return value
        y = (2*a+b)//d
        return (value + k0+2*k1+4*k2+8*k3+16*k4
                + y*(A+2*B+4*C+8*D+y*(E+2*F+4*G+y*(H+2*I+y*J))))

    # The x^4 term alone never requires a quartic recurrence.
    fourth = D or G or I or J
    if not fourth and (A or B or C or E or F or H):
        result = lower(n, a, b, d, c[:10])
        if k4:
            t = n*(n-1)//2
            result += k4*(t*(2*n-1)*(6*t-1)//15)
        return result

    t = n*(n-1)//2
    result = n*k0 + t*k1
    if k2 or k4:
        s = t*(2*n-1)//3
        result += k2*s
        if k4:
            result += k4*(s*(6*t-1)//5)
    if k3:
        result += k3*t*t
    if not fourth:
        return result
    if d == 1:
        return result + _edge(n, a, b, A, B, C, D, E, F, G, H, I, J)
    if not a:
        return result + _edge(n, 0, b//d, A, B, C, D, E, F, G, H, I, J)

    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if 2*a == d:
        return result + _pairs(n, 2*u+1, v, u+(2*b >= d), A, B, C, D, E, F, G, H, I, J)
    if 2*a > d:
        # Negate y exactly, using -floor(z/d) = floor((d-1-z)/d).
        u, a, v, b = -1-u, d-a, -v, d-1-b
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    height = (a*(n-1)+b)//d
    if not height:
        return result + _edge(n, u, v, A, B, C, D, E, F, G, H, I, J)

    # Work in units of 1/24. The coefficient pattern below stays integral
    # through shear, finite difference, summation and transposition.
    # P = y*(A + 2Bx + 6Cx² + 4Dx³ + y*(E + 6Fx + 6Gx²
    #                                  + y*(2H + 4Ix + Jy))).
    result *= 24
    A, B, C, D = 24*A, 12*B, 4*C, 6*D
    E, F, G, H, I, J = 24*E, 4*F, 4*G, 12*H, 6*I, 24*J

    while True:
        # Write P(x,u*x+y) as P(x,u*x) plus a polynomial divisible by y.
        # The six new coefficients also supply the pure x contribution.
        if u:
            I1 = I + u*J
            G1 = G + u*(I+I1)
            D1 = D + u*(3*G+u*(2*I+I1))
            F1 = F + u*H
            C1 = C + u*(F+F1)
            B1 = B + u*E
            s = t*(2*n-1)//3
            result += u*(A*t + (B+B1)*s + (3*(C+C1)-u*(F1-F))*t*t
                         + (2*(D+D1)-u*(G1-G))*(s*(6*t-1)//5))
            B, C, D, F, G, I = B1, C1, D1, F1, G1, I1

        # Charge the maximum residual level r to every column.
        r = v + height
        if r:
            result += r*(n*(A+r*(E+r*(2*H+r*J)))
                         + 2*t*(B+r*(3*F+2*r*I)+(2*n-1)*(C+r*G)+2*t*D))

        # At each z=0..height-1, columns x < L(z) lack level v+z+1.
        # L(z) = ceil((d*(z+1)-b)/a). Subtract the increment
        # P(x,v+z+1)-P(x,v+z) there. In our scaled coordinates it is
        # p+2qx+6wx²+4Dx³ + z*(2e+12fx+12Gx²) + z²*(6h+12Ix) + 4Jz³.
        odd = 2*v+1
        pair = v*(v+1)
        m = 6*pair+2
        p = A + odd*(E+(2*pair+1)*J) + m*H
        q = B + 3*odd*F + m*I
        w = C + odd*G
        start = d-b+a-1
        if height <= 2:
            length = start//a
            pairs = length*(length-1)
            result -= length*p + pairs*(q+(2*length-1)*w+pairs*D)
            if height == 1:
                return result//24

        e = E + 3*odd*H + m*J
        f = F + odd*I
        h = H + odd*J
        if height == 2:
            length = (start+d)//a
            pairs = length*(length-1)
            result -= (length*(p+2*e+6*h+4*J)
                       + pairs*(q+6*(f+I)+(2*length-1)*(w+2*G)+pairs*D))
            return result//24

        # Summing the displayed cubic for 0 <= x < L and negating gives
        # the next P(z,L). For example, the x³ term gives -D*L²*(L-1)².
        A, B, C, D, E, F, G, H, I, J = (
            q-w-p, 3*f-G-e, I-h, -J, 3*w-q-D, G-f, -I, D-w, -G, -D)

        # Recurse on L(z) with denominator a <= d/2. This is a tail
        # call. Detect an affine line or paired values before iterating.
        n, a, d = height, d, a
        u, a = divmod(a, d)
        v, b = divmod(start, d)
        if 2*a == d:
            result += _pairs(n, 2*u+1, v, u+(2*b >= d),
                             A, 2*B, 6*C, 4*D, E, 6*F, 6*G, 2*H, 4*I, J)
            return result//24
        if 2*a > d:
            u, a, v, b = -1-u, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        height = (a*(n-1)+b)//d
        if not height:
            result += _edge(n, u, v, A, 2*B, 6*C, 4*D, E, 6*F, 6*G, 2*H, 4*I, J)
            return result//24
        t = n*(n-1)//2
