"""Sum quartic rates on a rounded line by removing horizontal strips.

The working polynomial is twelve times the unpaid rate. Its x-only
terms go directly into the answer. Write the rest in the basis

    y (A + 2Bx + 3Cx² + 4Gx³)
  + y²(D + 3Ex + 6Hx²)
  + y³(F + 4Ix) + Jy⁴.

Binomial factors let the leading four coefficients pass to the next
strip problem by a signed reversal after one shear. There are no
polynomial objects, interpolation samples or saved plans.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    c0, c1, A, c3, B, D, c6, C, E, F, c10, G, H, I, J = c
    if n <= 2:
        y = b // d
        ans = c0 + y*(A + y*(D + y*(F + y*J)))
        if n == 1:
            return ans
        z = (a+b) // d
        return (ans + c0 + c1 + c3 + c6 + c10
                + z*(A+B+C+G + z*(D+E+H + z*(F+I + z*J))))

    # Constant levels collapse the entire rate to a polynomial in x.
    # This also covers pure x weights without invoking a second solver.
    if not a or not (G or H or I or J or A or B or C or D or E or F):
        if not a:
            y = b // d
            c0 += y*(A + y*(D + y*(F + y*J)))
            c1 += y*(B + y*(E + y*I))
            c3 += y*(C + y*H)
            c6 += y*G
        t = n*(n-1) >> 1
        ans = n*c0 + t*c1
        if c3 or c10:
            s = t*(2*n-1)//3
            ans += s*c3
            if c10:
                ans += (s*(6*t-1)//5)*c10
        return ans + (t*t)*c6 if c6 else ans

    if not (G or H or I or J) and lower is not None:
        ans = lower(n, a, b, d, c[:10])
        if c10:
            t = n*(n-1) >> 1
            ans += c10 * (t*(2*n-1)*(6*t-1)//15)
        return ans

    t = n*(n-1) >> 1
    s = t*(2*n-1)//3
    cube = t*t
    ans = 12*(n*c0 + t*c1 + s*c3 + cube*c6)
    if c10:
        ans += 12*c10*(s*(6*t-1)//5)
    A, B, C, D, E, F = 12*A, 6*B, 4*C, 12*D, 4*E, 12*F
    G, H, I, J = 3*G, 2*H, 3*I, 12*J

    while True:
        u, r = divmod(a, d)
        v, p = divmod(b, d)
        if 2*r > d:
            # Replace y by -y using floor((d-1-a*x-b)/d).
            # Only odd powers of y change sign.
            u, r, v, p = -u-1, d-r, -v, d-1-p
            A, B, C, G, F, I = -A, -B, -C, -G, -F, -I
        # z = y - u*x now rises from v to v+h. Charging every
        # position at the top leaves exactly the missing strips below.
        h = (r*(n-1) + p)//d
        top = v + h

        # Shear y = u*x + z. Accumulate the pure x terms using
        # power sums t, s, t², s*(6t-1)/5. The transformed mixed
        # coefficients also serve to evaluate the top edge z = v+h.
        if u:
            bu = B + u*D
            eu = E + u*F
            iu = I + u*J
            ue, ui = u*E, u*I
            cu = C + ue + u*eu
            hu = H + ui + u*iu
            gu = G + u*(2*H + hu + ui)
            ans += u*(t*A + s*(B+bu) + cube*(2*C+cu+ue)
                      + (s*(6*t-1)//5)*(3*G+gu+u*(3*H+ui)))
            B, C, E, G, H, I = bu, cu, eu, gu, hu, iu
        if top:
            ans += top*(n*(A + top*(D + top*(F + top*J)))
                        + t*(2*B + top*(3*E + 4*top*I))
                        + 3*s*(C + 2*top*H) + 4*cube*G)
        if not h:
            return ans // 12

        # Subtract the difference P(x,v+j+1)-P(x,v+j) on x < L(j),
        # where L(j) = ceil((d*(j+1)-p)/r), for 0 <= j < h.
        # At j=0 the difference has coefficients K, R, 3X, 4G in x.
        odd = 2*v + 1
        prod = v*(v+1)
        tri = 3*prod + 1
        K = A + odd*(D + (2*prod+1)*J) + tri*F
        R = 2*B + 3*odd*E + 4*tri*I
        X = C + 2*odd*H
        offset = d - p + r - 1
        if h <= 2:
            # One or two prefixes can be removed without transforming
            # the polynomial again. First take the strip at j = 0.
            length = offset // r
            pairs = length*(length-1) >> 1
            ans -= length*K + pairs*(R + (2*length-1)*X + 4*pairs*G)
            if h == 1:
                return ans // 12

        # The coefficients of j, j² and j³ in the difference are
        # (T + 6Yx + 12Hx²), (3Z + 12Ix) and 4J. Sum their powers of
        # x to L-1, negate, and collect terms in the same basis on (j,L).
        # C,E,F start even and stay even under both the shear and this
        # update, so R-X and 3Y-T are even as required.
        Y = E + 2*odd*I
        Z = F + 2*odd*J
        T = 2*D + 3*odd*F + 4*tri*J
        if h == 2:
            length = (offset+d) // r
            pairs = length*(length-1) >> 1
            ans -= (length*(K + T + 3*Z + 4*J)
                    + pairs*(R + 6*Y + 12*I + (2*length-1)*(X+4*H) + 4*pairs*G))
            return ans // 12
        f = (R-X) >> 1
        A, B, C = f-K, ((3*Y-T) >> 1) - H, 2*I-Z
        D, E, F = X-G-f, 2*H-Y, 2*G-X
        G, H, I, J = -J, -I, -H, -G

        # A positive height implies 0 < r <= d/2. Each reduction
        # halves the divisor or better and needs a fixed set of integers.
        n, a, b, d = h, d, offset, r
        t = n*(n-1) >> 1
        s = t*(2*n-1)//3
        cube = t*t
