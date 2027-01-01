"""Quartic sums by exchanging the two axes of a cubic difference.

Write X=2*x+1 and T=2*y. Strip the pure x terms once. Multiplying
the remaining cost by 192 gives
    P(X,T) = A*T + 2B*X*T + E*T²
           + 3C*X²*T + 3F*X*T² + H*T³
           + 4D*X³*T + 6G*X²*T² + 4I*X*T³ + J*T⁴.
The binomial factors make a shear integral in every homogeneous part.
The common scale clears both those factors and the powers of two.

Use Y=2*y+1 to label an increment. The half-difference
    R(X,Y) = (P(X,Y+1)-P(X,Y-1))/2
has coefficients A+H, B+2I, E+2J, C,F,H, D,G,I,J with respective
multipliers 1, 2,2, 3,6,3, 4,12,12,4. Swapping the arguments of R
just reverses each group. Recovering P needs three subtractions. Thus
all coefficient updates are integral, with no growing denominator.

Use the upper affine edge as a provisional sum. The missing part of
each horizontal strip is a prefix of columns. Its length is itself a
rounded line, so a new P with the exchanged half-difference sums exactly
these prefixes. Each reduction halves the divisor or better. The loop
uses a fixed number of integers and O(log(d+1)) arithmetic steps.
"""


def _power_sum(n, p, q, r, s, t):
    """Sum p+q*x+r*x²+s*x³+t*x⁴ for 0 <= x < n."""
    z = n*(n-1)
    return n*p + z*(30*q + 15*z*s + (2*n-1)*(10*r + (6*z-2)*t))//60


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    x0, x1, A, x2, B, E, x3, C, F, H, x4, D, G, I, J = c
    if n <= 4:
        y = b//d
        value = x0 + y*(A + y*(E + y*(H + y*J)))
        if n == 1:
            return value
        y = (a+b)//d
        value += x0+x1+x2+x3+x4 + y*(A+B+C+D + y*(E+F+G + y*(H+I + y*J)))
        if n > 2:
            for x in range(2, n):  # at most two more indices
                y = (a*x+b)//d
                value += (x0 + x*(x1 + x*(x2 + x*(x3+x*x4)))
                          + y*(A + x*(B + x*(C+x*D))
                               + y*(E + x*(F+x*G) + y*(H+x*I+y*J))))
        return value

    if not (D or G or I or J):
        if x4 and not (A or B or C or E or F or H):
            return _power_sum(n, x0, x1, x2, x3, x4)
        value = lower(n, a, b, d, c[:10])
        if x4:
            z = n*(n-1)
            value += x4*(z*(2*n-1)*(3*z-1)//30)
        return value

    # Normalize to y = u*x + v + floor((a*x+b)/d), 0 <= 2*a <= d.
    # Reflection uses -floor(w/d) = floor((d-1-w)/d).
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if a+a > d:
        u, a, v, b = -u-1, d-a, -v, d-1-b
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    height = (a*(n-1)+b)//d
    if not height and not v:
        # A line through the origin preserves each homogeneous degree.
        if not u:
            return _power_sum(n, x0, x1, x2, x3, x4)
        return _power_sum(n, x0, x1+u*A, x2+u*(B+u*E),
                          x3+u*(C+u*(F+u*H)), x4+u*(D+u*(G+u*(I+u*J))))
    half = a+a == d
    if height <= 1 or half:
        # Use a single affine line with at most one cubic correction.
        if half:
            # On even x, 2*y = (2*u+1)*x + 2*v. On odd x this same
            # expression needs either +1 or -1. Replace y by T/2 and
            # multiply the polynomial by 16 to keep all terms integral.
            up = b+b >= d
            u, w = 2*u+1, 2*v
            v = w if up else w-1
            x0, x1, x2, x3, x4 = 16*x0, 16*x1, 16*x2, 16*x3, 16*x4
            A, B, C, D = 8*A, 8*B, 8*C, 8*D
            E, F, G = 4*E, 4*F, 4*G
            H, I = 2*H, 2*I
        else:
            w = v+height
        p = A + w*(E + w*(H + w*J))
        q = B + w*(F + w*I)
        r = C + w*G
        if u:
            q += u*(E + w*(2*H + 3*w*J))
            r += u*(F + 2*w*I + u*(H + 3*w*J))
            s = D + u*(G + u*(I + u*J))
            value = _power_sum(n, x0+w*p, x1+u*p+w*q, x2+u*q+w*r,
                               x3+u*r+w*s, x4+u*s)
        else:
            value = _power_sum(n, x0+w*p, x1+w*q, x2+w*r, x3+w*D, x4)
        if not height:
            return value

        # On the affected indices correct by the difference between
        # adjacent lines. Differences of v², v³, v⁴ are t, z, t*(2e+1).
        e = v*(v+1)
        t, z = 2*v+1, 3*e+1
        p = A + t*(E + (2*e+1)*J) + z*H
        q = B + t*F + z*I
        r = C + t*G
        s = D
        if u:
            q += u*(2*E + 3*t*H + 4*z*J)
            r += u*(2*F + 3*t*I + u*(3*H + 6*t*J))
            s += u*(2*G + u*(3*I + 4*u*J))
        if half:
            m = n//2
            mm = m*m
            odds = m*(p + m*(q + (2*mm-1)*s)) + m*(4*mm-1)//3*r
            return (value + odds if up else value - odds)//16
        return value - _power_sum((d-b+a-1)//a, p, q, r, s, 0)

    result = 0
    if x0 or x1 or x2 or x3 or x4:
        result = 2880*_power_sum(n, x0, x1, x2, x3, x4)
    # Substitute x=(X-1)/2, y=T/2. Keep a further factor of 15 in
    # the running sum to clear the odd fourth-power sum.
    A, B = 96*A - 48*B + 24*C - 12*D, 24*(B-C) + 18*D
    C, D = 8*C - 12*D, 3*D
    E, F, G = 48*E - 24*F + 12*G, 8*(F-G), 2*G
    H, I, J = 24*H - 12*I, 3*I, 12*J
    subtract = False

    while True:
        # Shear T = u*X + W. The triangular additions give each group
        # of mixed terms. The row sums give the pure X coefficients.
        k = 2*v-u
        w = k + 2*height
        nn = n*n
        if u:
            B1 = B+u*E
            F1 = F+u*H
            C1 = C+u*F
            C2 = C1+u*F1
            I1 = I+u*J
            G1 = G+u*I
            G2 = G1+u*I1
            D1 = D+u*G
            D2 = D1+u*G1
            D3 = D2+u*G2

            # Upper edge W=w. The five weights are sums of X^0..X^4
            # over odd X=1,3,...,2*n-1 with 15/n factored in.
            p = w*(A + w*(E + w*(H+w*J)))
            q = u*A + w*(2*B1 + w*(3*F1+4*w*I1))
            r = u*(B+B1) + 3*w*(C2+2*w*G2)
            s = u*(C+C1+C2) + 4*w*D3
            t = u*(D+D1+D2+D3)
            edge = (15*(p + n*(q + (2*nn-1)*s)) +
                    (4*nn-1)*(5*r + (12*nn-7)*t))
        else:
            B1, C2, D3, F1, G2, I1 = B, C, D, F, G, I
            edge = 15*w*(A + w*(E + w*(H+w*J))
                         + n*(2*B + w*(3*F+4*w*I) + 4*(2*nn-1)*D)
                         + (4*nn-1)*(C+2*w*G)) if w else 0
        result += (-n if subtract else n)*edge
        if not height:
            break

        # From the top subtract every missing increment z=0..height-1
        # at x < L(z) = floor((d*z+d-b+a-1)/a). With Z=2*z+1 its
        # value is 2R(X,u*X+Z+k). Translate the sheared difference
        # by k, retaining the normalized multipliers of R.
        if k:
            two_i = 2*k*I1
            two_j = 2*k*J
            e = E+2*J
            p = A+H + k*(2*e + k*(3*H+2*two_j))
            q = B1+2*I1 + 3*k*(F1+two_i)
            r = C2 + 4*k*G2
            e += 3*k*(H+two_j)
            F1 += 2*two_i
            H += 2*two_j
        else:
            p, q, r, e = A+H, B1+2*I1, C2, E+2*J

        # The next polynomial is zero at L=0. Its half-difference in
        # L equals the translated R with X and Z exchanged, so summing
        # it over z gives exactly the missing strips.
        A, B, C, D = p-r, e-2*G2, H, J
        E, F, G = q-2*D3, F1, I1
        H, I, J = r, G2, D3
        subtract = not subtract
        offset = d-b+a-1
        if height <= 3:
            # Evaluate P(Z,2*L(z)) at the remaining odd Z directly.
            t = 2*(offset//a)
            tail = t*(A+2*B+3*C+4*D + t*(E+3*F+6*G + t*(H+4*I+t*J)))
            if height > 1:
                t = 2*((offset+d)//a)
                tail += t*(A+6*B+27*C+108*D + t*(E+9*F+54*G + t*(H+12*I+t*J)))
            if height == 3:
                t = 2*((offset+2*d)//a)
                tail += t*(A+10*B+75*C+500*D + t*(E+15*F+150*G + t*(H+20*I+t*J)))
            result += (-15 if subtract else 15)*tail
            break
        n, a, b, d = height, d, offset, a

        # A positive height requires a positive residual. Therefore
        # the new denominator is positive and at most half the old one.
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if a+a > d:
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        height = (a*(n-1)+b)//d
    return result//2880
