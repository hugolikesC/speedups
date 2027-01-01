"""Quartic floor sums from centered moments.

Use X = 2*x+1 and Y = 2*y. The ten entries A through J sum the terms

    Y, 2XY, 3X²Y, 4X³Y, Y², 3XY², 6X²Y², Y³, 4XY³, Y⁴.

The factor for X^i Y^j is binomial(i+j,j). It cancels the divisions in
the formulas for exchanged axes. When the remaining height is positive,
its next divisor is at most d//2 and its next length is at most n//2.
The quartic reduction therefore needs at most 50 active calls here. Moments
never depend on the input coefficients, which can be much larger than the
coordinates. Contract them only once after unwinding the Euclidean steps.
"""


def _reduce(n, a, b, d, c=None):
    """Interior calls return moments. Only the root has weights to apply."""
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    reflect = a + a > d
    if reflect:
        # -floor(t/d) = floor((d-1-t)/d). Reflect back on odd Y powers.
        u, a, v, b = -u - 1, d - a, -v, d - 1 - b
    w = 2*v - u
    # Y = u*X + w + 2*z with z nondecreasing from 0 to h.
    h = (a*(n-1) + b) // d
    if h > 1:
        # At height k < h, z <= k holds on the first L(k) positions.
        # L(k) = floor((d*k + d-b+a-1)/a). Start with z=h everywhere
        # and subtract each difference from 2*k to 2*k+2 over that prefix.
        offset = d - b + a - 1
        A, B, C, D, E, F, G, H, I, J = _reduce(h, d, offset, a)

        # For T=2*k+1 the four differences are 2, 4T, 6T²+2,
        # 8T³+8T. With V=2*L the sums of X^0 through X^3 on the
        # prefix are V/2, V²/4, (V³-V)/6, (V⁴-2V²)/8.
        # Multiplying those pairs gives these signed corrections.
        A, B, C, D, E, F, G, H, I, J = (
            -A, -E, A-H, 2*E-J, -B, -F, 2*B-I, -A-C, -2*E-G, -2*B-D
        )
        # Translate the corrections by w. Their zeroth Y moments vanish
        # because the differences of functions independent of Y are zero.
        if w:
            wa = w*A
            wb = 3*w*B
            J += w*(4*H + w*(6*E + 4*wa))
            I += w*(4*F + 2*wb)
            H += 3*w*(E + wa)
            G += 4*w*C
            F += wb
            E += 2*wa
    elif h:
        # A single jump replaces w+2 by w on the first length positions.
        # Evaluate the differences directly at their midpoint w+1.
        length = (d - b + a - 1) // a
        p = length*length
        z = w + 1
        zz = z*z
        A = -2*length
        B = -4*p
        C = A*(4*p - 1)
        D = 2*B*(2*p - 1)
        E = 2*z*A
        F = 3*z*B
        G = 4*z*C
        H = (3*zz + 1)*A
        I = 2*(3*zz + 1)*B
        J = 2*(zz + 1)*E
    elif c is not None:
        # The actual line is affine over the entire requested range.
        if reflect:
            u, v = -u, -v
        return _affine(n, u, v, c)
    else:
        A = B = C = D = E = F = G = H = I = J = 0

    # Add the horizontal upper edge w+2*h, then shear by u*X.
    # The first four sums of powers of X are p, n*q/3, r, n*q*(12p-7)/15.
    p = n*n
    q = 4*p - 1
    r = p*(2*p - 1)
    edge = w + 2*h
    if edge:
        t = n*edge
        A += t
        B += 2*n*t
        C += q*t
        D += 4*r*edge
        t *= edge
        E += t
        F += 3*n*t
        G += 2*q*t
        t *= edge
        H += t
        I += 4*n*t
        J += edge*t

    if u:
        # Expand (Y+u*X)^j from highest j down to keep the old moments
        # available. The multipliers already include the binomial factors.
        s = n*q // 3
        t = u*(s*(12*p - 7) // 5)
        J += u*(I + u*(G + u*(D + t)))
        I += u*(2*G + u*(3*D + 4*t))
        G += 3*u*(D + 2*t)
        D += 4*t
        t = u*r
        H += u*(F + u*(C + t))
        F += u*(2*C + 3*t)
        C += 3*t
        t = u*s
        E += u*(B + t)
        B += 2*t
        A += u*p

    if reflect:
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    if c is None:
        return A, B, C, D, E, F, G, H, I, J

    # Recover x=(X-1)/2 and y=Y/2. Every quotient below is the exact
    # sum of a monomial. Skip its conversion if its weight is zero.
    t = n*(n-1) // 2
    result = n*c[0] + t*c[1]
    if c[14]:
        result += c[14]*(J // 16)
    if c[13]:
        result += c[13]*((I - 4*H) // 64)
    if c[12]:
        result += c[12]*((G - 4*F + 6*E) // 96)
    if c[11]:
        result += c[11]*((D - 4*(C+A) + 6*B) // 64)
    if c[10]:
        result += c[10]*(t*(2*n-1)*(6*t-1) // 15)
    if c[9]:
        result += c[9]*(H // 8)
    if c[8]:
        result += c[8]*((F - 3*E) // 24)
    if c[7]:
        result += c[7]*((C - 3*(B-A)) // 24)
    if c[6]:
        result += c[6]*(t*t)
    if c[5]:
        result += c[5]*(E // 4)
    if c[4]:
        result += c[4]*((B - 2*A) // 8)
    if c[3]:
        result += c[3]*(t*(2*n-1) // 3)
    if c[2]:
        result += c[2]*(A // 2)
    return result


def _affine(n, u, v, c):
    # Horner substitution in y. The initial pij multiplies x^i y^j.
    (c0, c1, p01, c2, p11, p02, c3, p21, p12, p03,
     c4, p31, p22, p13, p04) = c
    if not u:
        c0 += v*(p01 + v*(p02 + v*(p03 + v*p04)))
        c1 += v*(p11 + v*(p12 + v*p13))
        c2 += v*(p21 + v*p22)
        c3 += v*p31
    elif not v:
        c1 += u*p01
        c2 += u*(p11 + u*p02)
        c3 += u*(p21 + u*(p12 + u*p03))
        c4 += u*(p31 + u*(p22 + u*(p13 + u*p04)))
    else:
        p03 += v*p04
        p13 += u*p04
        p02 += v*p03
        p12 += u*p03 + v*p13
        p22 += u*p13
        p01 += v*p02
        p11 += u*p02 + v*p12
        p21 += u*p12 + v*p22
        p31 += u*p22
        c0 += v*p01
        c1 += u*p01 + v*p11
        c2 += u*p11 + v*p21
        c3 += u*p21 + v*p31
        c4 += u*p31
    t = n*(n-1) // 2
    return (n*c0 + t*c1 + (t*(2*n-1) // 3)*c2 + t*t*c3
            + (t*(2*n-1)*(6*t-1) // 15)*c4)


def solve(n, a, b, d, c, lower):
    """Apply the cubic callback when the only possible quartic is x^4."""
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
    if not (c[11] or c[12] or c[13] or c[14]) and lower is not None:
        result = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1) // 2
            result += c[10]*(t*(2*n-1)*(6*t-1) // 15)
        return result
    if n <= 3:
        y = b // d
        z = (a+b) // d
        pair = (2*c[0] + c[1] + c[3] + c[6] + c[10]
                + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
                + z*(c[2] + c[4] + c[7] + c[11]
                     + z*(c[5] + c[8] + c[12] + z*(c[9] + c[13] + z*c[14]))))
        if n == 2:
            return pair
        z = (2*a+b) // d
        return (pair + c[0] + 2*c[1] + 4*c[3] + 8*c[6] + 16*c[10]
                + z*(c[2] + 2*c[4] + 4*c[7] + 8*c[11]
                     + z*(c[5] + 2*c[8] + 4*c[12] + z*(c[9] + 2*c[13] + z*c[14]))))
    if d == 1:
        return _affine(n, a, b, c)
    return _reduce(n, a, b, d, c)
