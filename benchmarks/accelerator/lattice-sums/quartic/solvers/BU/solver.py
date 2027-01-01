"""Quartic sums by carrying the requested price down a sequence of strips.

Remove pure powers of x once. The remaining price vanishes at y = 0.
With a rising residual staircase, charge the straight upper edge, then
subtract one vertical difference for every cell above the staircase.

A difference is cubic. Its sum over a strip of length L is quartic again
and vanishes at L = 0, so we can carry *only* the ten weights involving
the second coordinate. The binomial factors below make this transport
integral. There is one scale factor of 12 for the entire reduction.

Each step halves the denominator or better and uses a fixed number of
integers. Arithmetic costs depend on their bit lengths. Both the input
line and the transformed lines use floor division, including below zero.
"""


def _line(n, u, v, t, s, cube, fourth, A, B, D, C, E, F, G, H, I, J):
    """Terms containing y on a final affine line, ordinary coefficients."""
    if not u:
        if not v:
            return 0
        return v * (n*(A + v*(D + v*(F + v*J)))
                    + t*(B + v*(E + v*I)) + s*(C + v*H) + cube*G)
    # Evaluate P/y by Horner in y, contracting its four x coefficients
    # with the sums of y, xy, x²y, x³y.
    f = F + v*J
    i = I + u*J
    k = D + v*f
    cross = E + u*f + v*i
    m = H + u*i
    return ((A + v*k)*(v*n + u*t)
            + (B + u*k + v*cross)*(v*t + u*s)
            + (C + u*cross + v*m)*(v*s + u*cube)
            + (G + u*m)*(v*cube + u*fourth))


def solve(n, a, b, d, c, lower):
    """Sum c ordered by total degree, then increasing exponent of y."""
    if not n:
        return 0
    if n <= 3:
        y = b // d
        price = c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
        if n == 1:
            return price
        y = (a+b)//d
        price += c[0] + c[1] + c[3] + c[6] + c[10]
        price += y * (c[2] + c[4] + c[7] + c[11]
                      + y*(c[5] + c[8] + c[12] + y*(c[9] + c[13] + y*c[14])))
        if n == 2:
            return price
        y = (2*a+b)//d
        price += c[0] + 2*c[1] + 4*c[3] + 8*c[6] + 16*c[10]
        return price + y * (c[2] + 2*c[4] + 4*c[7] + 8*c[11]
                            + y*(c[5] + 2*c[8] + 4*c[12]
                                 + y*(c[9] + 2*c[13] + y*c[14])))

    # A pure x fourth power can be peeled off before using the cubic path.
    if not (c[11] or c[12] or c[13] or c[14]):
        price = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1)//2
            price += c[10] * (t*(2*n-1)*(6*t-1)//15)
        return price

    t = n*(n-1)//2
    s = t*(2*n-1)//3
    cube = t*t
    fourth = s*(6*t-1)//5
    price = n*c[0] + t*c[1] + s*c[3] + cube*c[6] + fourth*c[10]

    # Use the nearest integer slope. If the residual is negative,
    # negate y instead, since -floor(w/d) = floor((d-1-w)/d).
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    reflect = a+a > d
    if reflect:
        u, a, b = u+1, d-a, d-1-b
    height = (a*(n-1)+b)//d
    if not height:
        return price + _line(n, u, v, t, s, cube, fourth, c[2], c[4], c[5],
                             c[7], c[8], c[9], c[11], c[12], c[13], c[14])

    # 12 times the price containing y, in the basis
    # A*y + 2B*xy + D*y² + 6C*x²y + 6E*xy² + 2F*y³
    #     + 4G*x³y + 6H*x²y² + 4I*xy³ + J*y⁴.
    price *= 12
    A, B, D = 12*c[2], 6*c[4], 12*c[5]
    C, E, F = 2*c[7], 2*c[8], 6*c[9]
    G, H, I, J = 3*c[11], 2*c[12], 3*c[13], 12*c[14]

    while height:
        if reflect:
            u, v = -u, -v
            A, B, C, F, G, I = -A, -B, -C, -F, -G, -I

        # Now y = u*x+v+floor((a*x+b)/d), with 0 <= b < d.
        # The residual levels increase from zero to height inclusive.
        top = v + height
        if not (J or I or H or F or E or D):
            # For P = y*Q(x) the strip difference is just Q(x),
            # independent of the slope, intercept and strip number.
            if top:
                price += top*(n*A + 2*t*B + 6*s*C + 4*cube*G)
            if u:
                price += u*(t*A + 2*s*B + 6*cube*C + 4*fourth*G)
            alpha, beta, gamma = A, B, C
            delta = epsilon = phi = 0
        else:
            # Substitute y = u*x + z. Retain the mixed part in the same
            # basis, and accumulate the pure x coefficients for this edge.
            if u:
                b1 = B + u*D
                mid = C + u*E
                E += u*F
                c1 = mid + u*E
                mid4 = 3*H + u*I
                i1 = I + u*J
                shift = u*(I+i1)
                g1 = G + u*(mid4+shift)
                p1 = u*A
                p2 = u*(B+b1)
                p3 = 2*u*(C + mid + c1)
                p4 = u*(3*G + g1 + u*mid4)
                B, C, G, H, I = b1, c1, g1, H+shift, i1
            else:
                p1 = p2 = p3 = p4 = 0
            if top:
                price += n*top*(A + top*(D + top*(2*F + top*J)))
                p1 += 2*top*(B + top*(3*E + 2*top*I))
                p2 += 6*top*(C + top*H)
                p3 += 4*top*G
            price += t*p1 + s*p2 + cube*p3 + fourth*p4

            # The difference at z = v+j is
            # alpha + 2*j*(delta + j*(3*phi + 2*j*J))
            # + 2*x*(beta + 6*j*(epsilon + j*I))
            # + 6*x²*(gamma + 2*j*H) + 4*x³*G.
            w = v*(v+1)
            k = 2*v+1
            q = 6*w+2
            alpha = A + k*(D + (2*w+1)*J) + q*F
            beta = B + 3*k*E + q*I
            gamma = C + k*H
            if height > 1:
                delta = D + 3*k*F + q*J
                epsilon = E + k*I
                phi = F + k*J

        # In strip j, cells with a*x+b < d*(j+1) were overcharged.
        # These form a prefix of length ceil((d*(j+1)-b)/a).
        offset = d-b+a-1
        if height <= 3:
            # At most three strips. Apply their cubic sums directly,
            # including the common case of a single residual change.
            length = offset//a
            last = length-1
            price -= length*(alpha + last*(beta + (2*length-1)*gamma + length*last*G))
            if height == 1:
                return price // 12
            for j in range(1, height):
                length = (d*j + offset)//a
                last = length-1
                constant = alpha + 2*j*(delta + j*(3*phi + 2*j*J))
                first = beta + 6*j*(epsilon + j*I)
                second = gamma + 2*j*H
                tail = first + (2*length-1)*second + length*last*G
                price -= length*(constant + last*tail)
            return price // 12

        # Strip j is missing x < L = floor((d*j + offset)/a).
        # Sums of 1,2x,6x²,4x³ through L-1 are respectively L,
        # L(L-1), L(L-1)(2L-1), L²(L-1)². Negate and collect in j,L.
        A, B, D = beta-gamma-alpha, 3*epsilon-delta-H, 3*gamma-beta-G
        C, E, F = I-phi, H-epsilon, G-gamma
        G, H, I, J = -J, -I, -H, -G

        # At every nonterminal step the new denominator is at most d/2.
        n, a, d = height, d, a
        u, a = divmod(a, d)
        v, b = divmod(offset, d)
        reflect = a+a > d
        if reflect:
            u, a, b = u+1, d-a, d-1-b
        height = (a*(n-1) + b)//d
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        cube = t*t
        fourth = s*(6*t-1)//5

    # A zero residual height leaves exactly y = u*x+v, even when
    # rounding up the integer slope. Undo the basis multipliers here.
    price += _line(n, u, v, t, s, cube, fourth, A, 2*B, D, 6*C, 6*E, 2*F,
                   4*G, 6*H, 4*I, J)
    return price // 12
