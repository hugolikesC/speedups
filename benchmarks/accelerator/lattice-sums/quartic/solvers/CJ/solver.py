"""Sum a quartic on a rounded line by swapping axes in horizontal strips.

After removing the pure powers of x, store twelve times the polynomial as

    y   (A + 2 B x + 6 C x² + 4 D x³)
  + y²  (E + 6 F x + 6 G x²)
  + y³  (2 H + 4 I x)
  + y⁴   J.

These multipliers absorb every denominator introduced by summing a
cubic difference. The transform below maps integers back to integers
in the same basis, so the scale stays at twelve throughout.

Write y=u*x+v+floor((a*x+b)/d) with reduced a,b. Replace the floor
by its last value h and sum the resulting ordinary polynomial. To undo
the extra levels, subtract each level's increment over the prefix that
never reached it. This yields one new quartic in the level and prefix
length. Reflection halves both the length and divisor at each reduction.
Only a fixed number of integers are live. Pointwise summation is limited
to lengths up to four.
"""


def _plain(n, p0, p1, p2, p3, p4):
    """Ordinary power sums for the affine and x-only cases."""
    t = n * (n - 1) // 2
    ans = n * p0 + t * p1
    if p2 or p4:
        s = t * (2 * n - 1) // 3
        ans += p2 * s
        if p4:
            ans += p4 * (s * (6 * t - 1) // 5)
    if p3:
        ans += p3 * (t * t)
    return ans


def _fourths(n):
    # The forward difference is n**4 even at negative n.
    t = n * (n - 1)
    return t * (2*n - 1) * (3*t - 1) // 30


def _regular(n, v, h, j, start, width):
    """Sum x**(4-j)*y**j when the crossings form an arithmetic progression."""
    r = v + h
    if j == 4:
        # All interior levels have the same multiplicity.
        result = start*v**4 + (n - start - width*(h-1))*r**4
        if h == 2:
            result += width * (v+1)**4
        elif h > 2:
            result += width * (_fourths(r) - _fourths(v+1))
        return result

    # From r**j times the x power sum subtract, at each crossing z,
    # the change in (v+z)**j times that sum up to L=start+width*z.
    # The latter contains Q=L*(L-1). What remains after factoring Q
    # from the correction is another quadratic in z.
    t = n*(n-1)
    odd = 2*start - 1
    q0, q1, q2 = start*(start-1), width*odd, width*width
    if j == 1:
        top, div = r*t*t, 4
        k0, k1, k2 = q0, q1, q2
    elif j == 2:
        top, div = r*r*t*(2*n-1), 6
        s = 2*v + 1
        k0, k1, k2 = s*odd, 2*(odd+s*width), 4*width
    else:
        top, div = r**3*t, 2
        k0, k1, k2 = 3*v*(v+1)+1, 6*v+3, 3
    if h == 1:
        return (top - q0*k0) // div
    if h == 2:
        return (top - q0*k0 - (q0+q1+q2)*(k0+k1+k2)) // div
    removed = _plain(h, q0*k0, q0*k1 + q1*k0, q0*k2 + q1*k1 + q2*k0,
                     q1*k2 + q2*k1, q2*k2)
    return (top - removed) // div


def solve(n, a, b, d, c, lower):
    """Return the sum of P(x,floor((a*x+b)/d)) over 0 <= x < n."""
    if not n:
        return 0
    p0, p1, A, p2, B, E, p3, C, F, H, p4, D, G, I, J = c
    if n == 1:
        y = b // d
        return p0 + y * (A + y * (E + y * (H + y * J)))
    if not (D or G or I or J):
        if not (A or B or C or E or F or H):
            return _plain(n, p0, p1, p2, p3, p4)
        result = lower(n, a, b, d, c[:10])
        if p4:
            result += p4 * _fourths(n)
        return result

    if n <= 4:
        y = b // d
        z = (a+b) // d
        result = (2*p0 + p1 + p2 + p3 + p4 + y*(A + y*(E + y*(H + y*J)))
                  + z*(A+B+C+D + z*(E+F+G + z*(H+I + z*J))))
        if n == 2:
            return result
        for x in range(2, n):
            y = (a * x + b) // d
            result += (p0 + x*(p1 + x*(p2 + x*(p3 + x*p4)))
                       + y*(A + x*(B + x*(C + x*D))
                            + y*(E + x*(F + x*G) + y*(H + x*I + y*J))))
        return result

    u, a = divmod(a, d)
    v, b = divmod(b, d)
    h = (a * (n - 1) + b) // d
    if not h or h == n - 1:
        # Residual increments are zero or one. If their sum is either
        # extreme, the whole line is affine even for nonintegral slopes.
        if h:
            u += 1
        if not v:
            p1 += u*A
            p2 += u*(B + u*E)
            p3 += u*(C + u*(F + u*H))
            p4 += u*(D + u*(G + u*(I + u*J)))
        elif not u:
            p0 += v*(A + v*(E + v*(H + v*J)))
            p1 += v*(B + v*(F + v*I))
            p2 += v*(C + v*G)
            p3 += v*D
        else:
            # First substitute into the cubic remaining after removing y.
            uj = u*J
            uh = u*H
            g0 = A + v*(E + v*(H + v*J))
            g1 = B + u*E + v*(F + 2*uh + v*(I + 3*uj))
            g2 = C + u*(F + uh) + v*(G + u*(2*I + 3*uj))
            g3 = D + u*(G + u*(I + uj))
            p0 += v*g0
            p1 += u*g0 + v*g1
            p2 += u*g1 + v*g2
            p3 += u*g2 + v*g3
            p4 += u*g3
        return _plain(n, p0, p1, p2, p3, p4)

    pure = _plain(n, p0, p1, p2, p3, p4) if p0 or p1 or p2 or p3 or p4 else 0
    # A lone quartic coefficient can be very wide. Multiply by it once.
    factor = 1
    if not (A or B or C or E or F or H):
        power = 0
        if D and not (G or I or J):
            factor, D, power = D, 1, 1
        elif G and not (D or I or J):
            factor, G, power = G, 1, 2
        elif I and not (D or G or J):
            factor, I, power = I, 1, 3
        elif not (D or G or I):
            factor, J, power = J, 1, 4

        if power:
            if 2*a > d or (2*a == d and u == -1):
                u, a, v, b, h = -u-1, d-a, -v, d-1-b, n-1-h
                if power & 1:
                    factor = -factor
            # One or two crossings always fit an arithmetic progression.
            # For x³y any whole slope contributes only u*x^4.
            if (not u or power == 1) and (h <= 2 or d % a == 0):
                start = (d - b + a - 1) // a
                width = (2*d - b + a - 1) // a - start if h > 1 else 0
                value = _regular(n, v, h, power, start, width)
                if u:
                    value += u * _fourths(n)
                return pure + factor * value

    A, B, C, D = 12*A, 6*B, 2*C, 3*D
    E, F, G, H, I, J = 12*E, 2*F, 2*G, 6*H, 3*I, 12*J
    answer = 0
    while True:
        if 2*a > d:
            # Replace y by -y. The residual height becomes n-1-h by
            # floor((d-1-z)/d) = -floor(z/d), even for a negative z.
            u, a, v, b, h = -u-1, d-a, -v, d-1-b, n-1-h
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I

        # For the top edge y=u*x+r, sum y times a cubic in x.
        # First shear by u. Reuse these terms for the strip transform.
        r = v + h
        t = n * (n - 1) // 2
        if u:
            ui, uf = u*I, u*F
            ii = I + u*J
            gg = G + ui + u*ii
            dd = D + u*(2*G + gg + ui)
            ff = F + u*H
            cc = C + uf + u*ff
            bb = B + u*E

            g0 = A + r*(E + r*(2*H + r*J))
            g1 = B + bb + r*(2*F + 4*ff + r*(I + 3*ii))
            g2 = 2*(2*C + cc + uf) + r*(3*(G + gg) + 2*ui)
            g3 = 3*D + dd + u*(3*G + ui)
            s = t * (2*n - 1) // 3
            cube = t*t
            answer += (g0*(n*r + t*u) + g1*(t*r + s*u)
                       + g2*(s*r + cube*u))
            if g3:
                answer += g3 * (cube*r + u*(s*(6*t-1)//5))
        else:
            bb, cc, dd, ff, gg, ii = B, C, D, F, G, I
            if r:
                answer += r * (n*(A + r*(E + r*(2*H + r*J)))
                               + 2*t*(B + r*(3*F + 2*r*I)
                                      + (2*n - 1)*(C + r*G) + 2*t*D))
        if not h:
            break

        # At level z=0..h-1 the top edge overcounts the prefix of
        # length L=floor((d*z+d-b+a-1)/a). Write w=u*x+v+z. The
        # increment P(x,w+1)-P(x,w) has coefficients in powers of x
        #   k0 + 2*k1*z + 6*hz*z² + 4*J*z³
        #   2*j0 + 12*fz*z + 12*ii*z²
        #   6*cz + 12*gg*z
        #   4*dd.
        odd = 2*v + 1
        pair = v*(v+1)
        k = 6*pair + 2
        k0 = A + odd*(E + (2*pair+1)*J) + k*H
        j0 = bb + 3*odd*ff + k*ii
        cz = cc + odd*gg
        offset = d - b + a - 1
        # With just one or two levels, sum the strips directly.
        if h <= 2:
            length = offset // a
            t = length*(length-1)
            answer -= length*k0 + t*(j0 + (2*length-1)*cz + t*dd)
            if h == 1:
                break

        k1 = E + 3*odd*H + k*J
        fz = ff + odd*ii
        hz = H + odd*J
        if h == 2:
            length = (offset+d) // a
            t = length*(length-1)
            answer -= (length*(k0 + 2*k1 + 6*hz + 4*J)
                       + t*(j0 + 6*(fz+ii) + (2*length-1)*(cz+2*gg) + t*dd))
            break
        # Negate the prefix sum and collect powers of (z,L) in the
        # original scaled basis. Every term contains a factor L.
        A, B, C = j0 - cz - k0, 3*fz - gg - k1, ii - hz
        E, F, H = 3*cz - dd - j0, gg - fz, dd - cz
        D, G, I, J = -J, -ii, -gg, -dd

        # Positive height implies a>0. Both n and d at least halve.
        n, a, d = h, d, a
        u, a = divmod(a, d)
        v, b = divmod(offset, d)
        h = (a * (n - 1) + b) // d
    return pure + factor * (answer // 12)
