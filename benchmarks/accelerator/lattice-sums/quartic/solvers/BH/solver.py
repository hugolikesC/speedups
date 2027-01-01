"""Sum an integer quartic along a floor line by transposing its differences.

Write P for the terms containing y. Its forward difference Q in y is a
cubic. An upper affine edge gives the easy sum. The excess over the
requested staircase is a set of prefixes of Q, one per horizontal strip.
Summing a cubic over each prefix gives another quartic P with P(x,0)=0.
Equivalently, the next difference is just the old cubic with an integer
affine substitution and a minus sign. This also handles polynomials built
as discrete primitives, without materializing a table of mixed moments.

For residual height h, strip z runs from 0 to h-1. Its excess occurs
exactly where a*x+b < d*(z+1), a prefix of length L(z). The new cost
at (z,L) is -sum(Q(x,u*x+v+z) for x in range(L)). Taking its difference
in L gives -Q(L,u*L+v+z), so the cubic always has integer coefficients.
All divisions in the strip formulas are exact with the indicated scale.

Reflection makes every new denominator at most half as large. The loop
uses O(log(d+1)) integer operations and a constant number of integers.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    p, q, A, s, B, E, t, C, F, H, w, D, G, I, J = c
    if n == 1:
        y = b // d
        return p + y * (A + y * (E + y * (H + y * J)))
    if n == 2:
        y, z = b // d, (a + b) // d
        return (2*p + q + s + t + w + y * (A + y * (E + y * (H + y * J)))
                + z * (A+B+C+D + z * (E+F+G + z * (H+I + z*J))))

    quartic_y = D or G or I or J
    if not quartic_y and (A or B or C or E or F or H):
        value = lower(n, a, b, d, c[:10])
        if w:
            pairs = n * (n - 1) // 2
            value += w * (pairs * (2*n - 1) * (6*pairs - 1) // 15)
        return value

    # Remove the pure x terms once. The four nonconstant sums of powers
    # are pairs, pairs*(2*n-1)/3, pairs**2 and pairs*(2*n-1)*(6*pairs-1)/15.
    pairs = n * (n - 1) // 2
    value = n*p + pairs*q
    if s:
        value += s * (pairs * (2*n - 1) // 3)
    if t:
        value += t * pairs * pairs
    if w:
        value += w * (pairs * (2*n - 1) * (6*pairs - 1) // 15)
    if not quartic_y:
        return value

    # Write y = u*x + v + floor((a*x+b)/d), with 0 <= a <= d/2.
    # When reflecting, -floor(z/d) = floor((d-1-z)/d). Negate the
    # coefficients of the odd powers of y to preserve P.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    if 2*a > d:
        u, a, v, b = -u-1, d-a, -v, d-1-b
        A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
    height = (a * (n - 1) + b) // d

    # For one or two horizontal plateaus use the original coefficients.
    if not u and height <= 1:
        if not height:
            if not v:
                return value
            return value + v * (n * (A + v * (E + v * (H + v*J)))
                                + pairs * (B + v * (F + v*I) + pairs*D)
                                + (pairs * (2*n-1) // 3) * (C + v*G))
        k = (d - b + a - 1) // a
        ht = k * (k - 1) // 2
        xx = ht * (2*k - 1) // 3
        if v:
            value += v * (k * (A + v * (E + v * (H + v*J)))
                          + ht * (B + v * (F + v*I) + ht*D) + xx * (C + v*G))
        r = v + 1
        if r:
            value += r * ((n-k) * (A + r * (E + r * (H + r*J)))
                          + (pairs-ht) * (B + r * (F + r*I) + (pairs+ht)*D)
                          + (pairs * (2*n-1) // 3 - xx) * (C + r*G))
        return value

    scaled = height != 0
    if scaled:
        # Store 12P as
        # y*(A + Bx + 3Cx² + 4Dx³ + y*(E + 3Fx + 6Gx² + y*(H + 4Ix + Jy))).
        # These factors make the shear of each homogeneous part triangular.
        value *= 12
        A, B, C, D = 12*A, 12*B, 4*C, 3*D
        E, F, G, H, I, J = 12*E, 4*F, 2*G, 12*H, 3*I, 12*J

    while height:
        r = v + height
        # A primitive of a polynomial in x alone is linear in y. Its
        # difference is independent of z, even when the slope is steep.
        if not (E or F or G or H or I or J):
            value += r * (n*A + pairs*(B + (2*n-1)*C + 4*pairs*D))
            if u:
                xx = pairs * (2*n-1) // 3
                value += u * (pairs*A + xx*B + 3*pairs*pairs*C
                              + 4*D*(xx*(6*pairs-1)//5))
            if height == 1:
                length = (d - b + a - 1) // a
                ht = length * (length - 1) // 2
                return (value - length*A - ht*(B + (2*length-1)*C + 4*ht*D)) // 12
            j = (B-C) // 2
            A, E, H, J = j-A, C-j-D, 2*D-C, -D
            B = C = D = 0
        elif not u and not (B or C or D or F or G or I):
            # A cost in y alone on a horizontal strip becomes its
            # negative cubic difference times the prefix length L.
            # Only the first slope can be zero, with height >= 2 here.
            value += n * r * (A + r * (E + r * (H + r*J)))
            twice = 2*v + 1
            prod = v * (v+1)
            f = 3*prod + 1
            k = A + twice * (E + (2*prod + 1)*J) + f*H
            A, B, C, D = -k, -2*E-3*twice*H-4*f*J, -H-2*twice*J, -J
            E = H = J = 0
        else:
            # Sum the upper line y = u*x + r. Reuse the sheared coefficients
            # of its cubic difference for the strip update below.
            if not u:
                if r:
                    value += r * (n * (A + r * (E + r * (H + r*J)))
                                  + pairs * (B + r * (3*F + 4*r*I)
                                             + (2*n-1) * (C + 2*r*G) + 4*pairs*D))
            else:
                i1 = I + u*J
                g1 = G + u*I
                g2 = g1 + u*i1
                d1 = D + u*G
                d2 = d1 + u*g1
                d3 = d2 + u*g2
                f1 = F + u*H
                c1 = C + u*F
                c2 = c1 + u*f1
                ue = u*E
                p0 = A + r * (E + r * (H + r*J))
                p1 = B + ue + r * (F + 2*f1 + r * (I + 3*i1))
                p2 = C + c1 + c2 + r * (G + 2*g1 + 3*g2)
                p3 = D + d1 + d2 + d3
                xx = pairs * (2*n-1) // 3
                xxx = pairs * pairs
                value += (p0 * (r*n + u*pairs) + p1 * (r*pairs + u*xx)
                          + p2 * (r*xx + u*xxx) + p3 * (r*xxx + u*(xx*(6*pairs-1)//5)))
                B, C, D, F, G, I = B + 2*ue, c2, d3, f1, g2, i1
            # Strip z removes the difference at y = u*x+v+z for x < L(z).
            # At z=0 it is k + linear*x + 3*m*x² + 4*D*x³.
            twice = 2*v + 1
            prod = v * (v+1)
            f = 3*prod + 1
            k = A + twice * (E + (2*prod + 1)*J) + f*H
            t2, t3, f4 = 2*twice, 3*twice, 4*f
            linear = B + t3*F + f4*I
            m = C + t2*G
            if height == 1:
                length = (d - b + a - 1) // a
                ht = length * (length - 1) // 2
                return (value - length*k - ht*(linear + (2*length-1)*m + 4*ht*D)) // 12

            # Negative prefix of the difference, summed in x, as a polynomial
            # in (z,L). Differences stay divisible coefficientwise by 12 under
            # substitution and reflection. Thus linear and m are both even.
            j = (linear - m) // 2
            slope = 2*E + t3*H + f4*J
            cross = F + t2*I
            A, B, C = j-k, 3*cross-slope-2*G, 2*I-H-t2*J
            E, F, H = m-j-D, 2*G-cross, 2*D-m
            D, G, I, J = -J, -I, -G, -D

        # L(z) = ceil((d*(z+1)-b)/a). Positive height implies a > 0.
        n, a, b, d = height, d, d - b + a - 1, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, B, C, D, H, I = -A, -B, -C, -D, -H, -I
        height = (a * (n - 1) + b) // d
        pairs = n * (n-1) // 2

    # The final line is affine on this whole interval. Expand P/y by
    # Horner and multiply its coefficients by sums of x**i * (u*x+v).
    if scaled:
        C, D, F, G, I = 3*C, 4*D, 3*F, 6*G, 4*I
    if E or F or G or H or I or J:
        h0, h1 = H + v*J, I + u*J
        e0, e1, e2 = E + v*h0, F + v*h1 + u*h0, G + u*h1
        A, B, C, D = A + v*e0, B + v*e1 + u*e0, C + v*e2 + u*e1, D + u*e2
    xx = pairs * (2*n-1) // 3
    xxx = pairs * pairs
    value += (A * (v*n + u*pairs) + B * (v*pairs + u*xx)
              + C * (v*xx + u*xxx) + D * (v*xxx + u*(xx*(6*pairs-1)//5)))
    return value // 12 if scaled else value
