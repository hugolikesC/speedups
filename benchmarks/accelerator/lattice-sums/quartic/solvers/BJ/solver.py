"""Quartic floor sums by transposing a cubic density on cell centers.

Set X=2*x+1, Y=2*j+1 and F(X,Y)=8*(P(x,j+1)-P(x,j)). Telescoping
over 0 <= j < y recovers eight times P(x,y)-P(x,0). Negative upper
limits use the oriented sum, so this identity works on either side of zero.

Choose the nearest integer slope u. Write y=u*x+v+e*f(x) with e=+1
or -1 and f(x)=floor((r*x+s)/d) nondecreasing from zero to h. Sum up to
the affine edge u*x+v+e*h, then correct each column by h-f(x) cells
with sign -e. The z-th correction from that edge is needed precisely
when f(x)<h-z, so it covers a prefix of x. Its height coordinate is
the doubled edge minus e*(2*z+1). Exchanging z and x gives another
cubic density on a rounded line, with no growing scale factor.
Each nonterminal step replaces d by a positive residual at most d//2.
Thus the loop takes O(log(d+1)) reductions and a fixed number of integers.
The edge sums use units of 24 times the density, or 192 times the cost.
"""


def _fourth(n):
    t = n * (n - 1)
    return t * (2*n - 1) * (3*t - 1) // 30


def _straight(n, u, r, c):
    """Sum P(x,u*x+r)-P(x,0) by substituting into the cubic after removing y."""
    if not (u or r):
        return 0
    s = n * (n - 1) // 2
    t = s * (2*n - 1) // 3
    if not u:
        p = c[2] + r*(c[5] + r*(c[9] + r*c[14]))
        q = c[4] + r*(c[8] + r*c[13])
        return r * (p*n + q*s + (c[7]+r*c[12])*t + c[11]*s*s)

    j = c[9] + r*c[14]
    k = c[13] + u*c[14]
    A = c[5] + r*j
    B = c[8] + u*j + r*k
    C = c[12] + u*k
    return ((c[2] + r*A) * (r*n + u*s)
            + (c[4] + u*A + r*B) * (r*s + u*t)
            + (c[7] + u*B + r*C) * (r*t + u*s*s)
            + (c[11] + u*C) * (r*s*s + u*_fourth(n)))


def _halves(n, u, v, carry, c):
    """For a half-integral slope, x=2*k and x=2*k+1 give two lines."""
    step = 2*u + 1
    even = (0, 0, c[2], 0, 2*c[4], c[5], 0, 4*c[7], 2*c[8], c[9],
            0, 8*c[11], 4*c[12], 2*c[13], c[14])
    odd = (0, 0, c[2]+c[4]+c[7]+c[11], 0, even[4]+even[7]+6*c[11],
           c[5]+c[8]+c[12], 0, even[7]+12*c[11], even[8]+even[12],
           c[9]+c[13], 0, even[11], even[12], even[13], c[14])
    return (_straight((n+1)//2, step, v, even)
            + _straight(n//2, step, u+v+carry, odd))


def _jump(n, u, v, c):
    """Sum P(x,y+1)-P(x,y) along y=u*x+v for a single residual step."""
    # The coefficients of y**2 and y**3 in the difference together
    # give (L0+L1*x)*y**2 after substituting for one factor of y.
    L0 = 3*c[9] + (6+4*v)*c[14]
    L1 = 3*c[13] + 4*u*c[14]
    M0 = 2*c[5] + 3*c[9] + 4*c[14] + v*L0
    M1 = 2*c[8] + 3*c[13] + u*L0 + v*L1
    M2 = 2*c[12] + u*L1
    t = n*(n-1)//2
    return ((c[2]+c[5]+c[9]+c[14]+v*M0)*n
            + (c[4]+c[8]+c[13]+u*M0+v*M1)*t
            + (c[7]+c[12]+u*M1+v*M2)*(t*(2*n-1)//3)
            + (c[11]+u*M2)*t*t)


def solve(n, a, b, d, c, lower):
    """Sum a total-degree-four polynomial on x and floor((a*x+b)/d)."""
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
    if not (c[11] or c[12] or c[13] or c[14]) and lower is not None:
        base = lower(n, a, b, d, c[:10])
        return base + c[10]*_fourth(n) if c[10] else base

    # Remove the part independent of y only once.
    t = n * (n - 1) // 2
    base = c[0]*n + c[1]*t
    if c[3]:
        base += c[3]*t*(2*n-1)//3
    if c[6]:
        base += c[6]*t*t
    if c[10]:
        base += c[10]*_fourth(n)
    if d == 1:
        return base + _straight(n, a, b, c)
    if not a:
        return base + _straight(n, 0, b//d, c)
    if n <= 4:
        for x in range(n):
            y = (a*x + b) // d
            p = c[2] + x*(c[4] + x*(c[7] + x*c[11]))
            q = c[5] + x*(c[8] + x*c[12])
            base += y * (p + y*(q + y*(c[9] + x*c[13] + y*c[14])))
        return base

    answer = 0
    while True:
        u, r = divmod(a, d)
        v, s = divmod(b, d)
        # y = u*x + v +/- floor((r*x+s)/d). Reflection uses
        # -floor(z/d) = floor((d-1-z)/d), including exact multiples.
        reflected = r + r > d
        if reflected:
            u, r, s = u+1, d-r, d-1-s
        h = (r*(n-1) + s) // d
        top = v-h if reflected else v+h
        if c is not None:
            if not h:
                return base + _straight(n, u, top, c)
            if 2*r == d:
                return base + _halves(n, u, v, s >= r, c)
            if h == 1:
                k = (d-s+r-1)//r
                edge = base + _straight(n, u, top, c)
                if not u:
                    return edge + _straight(k, 0, v, c) - _straight(k, 0, top, c)
                if reflected:
                    return edge + _jump(k, u, top, c)
                return edge - _jump(k, u, v, c)
            # F = A+B*X+C*X²+D*X³ + (E+F1*X+G*X²)*Y
            #     + (H+I*X)*Y² + J*Y³. The central differences of
            # y, y², y³, y⁴ are 1, Y, (3Y²+1)/4, (Y³+Y)/2.
            A = 8*c[2] - 4*c[4] + 2*c[7] - c[11] + 2*c[9] - c[13]
            B = 4*c[4] - 4*c[7] + 3*c[11] + c[13]
            C = 2*c[7] - 3*c[11]
            D = c[11]
            E = 8*c[5] - 4*c[8] + 2*c[12] + 4*c[14]
            F1 = 4*(c[8] - c[12])
            G = 2*c[12]
            H = 6*c[9] - 3*c[13]
            I = 3*c[13]
            J = 4*c[14]
            c = None

        # The doubled upper edge is Q = u*X + w. For F(X,Y+Q)
        # compute the constant term (P0..P3), the change in the linear
        # coefficient (T0..T2), and the sum of old and new quadratic
        # coefficients (S0,S1). Each is a polynomial in X.
        w = 2*top - u
        # Summing 1,Y,Y²,Y³ over odd centers below Q gives the identity
        # 24*sum(F) = Q*(6*(F(X,0)+F(X,Q)) - 2*S - Q*T).
        # n, n2, n3, n4 sum the first four powers starting at X**0.
        n2 = n*n
        n3 = n*(4*n2-1)//3
        n4 = n2*(2*n2-1)
        if not u:
            # A horizontal edge needs no fourth power sum. This can only
            # occur at entry, since the transposed slope is at most -2.
            l0 = H + w*J
            P0, P1 = A + w*(E+w*l0), B + w*(F1+w*I)
            P2, P3 = C + w*G, D
            S0, S1 = 3*l0-H, 2*I
            T0, T1, T2 = w*S0, w*S1, 0
            answer += w*(6*((A+P0)*n + (B+P1)*n2 + (C+P2)*n3 + 2*D*n4)
                         - (2+w*w)*(S0*n + S1*n2))
        else:
            # Rj is sum(Q*X**j) for the current range.
            R0, R1 = w*n + u*n2, w*n2 + u*n3
            R2 = w*n3 + u*n4
            R3 = w*n4 + u*(n*(n2*(48*n2-40)+7)//15)
            if not h:
                # No further strips. Substitute Q directly into the
                # odd power sums and skip the translation of F.
                l0, l1 = 4*H + w*(3*J), 4*I + u*(3*J)
                m0 = 6*(E-J) + w*l0
                m1 = 6*F1 + w*l1 + u*l0
                m2 = 6*G + u*l1
                answer += ((12*A-4*H+w*m0)*R0 + (12*B-4*I+w*m1+u*m0)*R1
                           + (12*C+w*m2+u*m1)*R2 + (12*D+u*m2)*R3)
                break
            l0, l1 = H + w*J, I + u*J
            m0, m1, m2 = E + w*l0, F1 + u*l0 + w*l1, G + u*l1
            P0, P1 = A + w*m0, B + u*m0 + w*m1
            P2, P3 = C + u*m1 + w*m2, D + u*m2
            S0, S1 = 3*l0 - H, 3*l1 - I
            T0, T1, T2 = w*S0, u*S0 + w*S1, u*S1
            answer += ((6*(A+P0) - 2*S0 - w*T0)*R0
                       + (6*(B+P1) - 2*S1 - u*T0 - w*T1)*R1
                       + (6*(C+P2) - u*T1 - w*T2)*R2
                       + (6*(D+P3) - u*T2)*R3)

        # Strip z contains x < floor((d*(h-z)-s+r-1)/r). For its
        # center Z=2*z+1 transpose to -F(X,Q-Z) or, after reflection,
        # +F(X,Q+Z). The new first coordinate is Z and the second X.
        shifted_I = S1 - I
        B, D, F1, I = E + T0, J, F1 + T1, G + T2
        if reflected:
            A, C, E, G, H, J = P0, S0-H, P1, shifted_I, P2, P3
        else:
            A, C, E, G, H, J = -P0, H-S0, -P1, -shifted_I, -P2, -P3
        n, a, b, d = h, -d, d*h-s+r-1, r
        if n <= 2:
            # At most two columns remain. Sum directly at Z=1 and Z=3.
            k = b // d
            k2 = k*k
            answer += 24*((A+B+C+D)*k + (E+F1+G)*k2
                          + (H+I)*(k*(4*k2-1)//3) + J*k2*(2*k2-1))
            if n == 2:
                k = (b+a) // d
                k2 = k*k
                answer += 24*((A+3*(B+3*(C+3*D)))*k + (E+3*(F1+3*G))*k2
                              + (H+3*I)*(k*(4*k2-1)//3) + J*k2*(2*k2-1))
            break
    return base + answer // 192
