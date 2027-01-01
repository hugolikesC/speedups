"""Quartic floor sums via a cubic first difference at cell centers.

Remove P(x,0) once. Store the remaining polynomial by its vertical
difference W(2*x+1,2*j+1) = 24*(P(x,j+1)-P(x,j)). Summing W up to
height w recovers the missing part of 24*P, including for negative w
by oriented summation. The centered coordinates make a reflected strip
a sign change. The strip weights remain integral and at most cubic.
A factor of eight clears denominators when recovering a primitive in
odd coordinates, so every correction uses units of 1/(8*24).

Each descent replaces the residual height by its maximum over the
interval. The resulting edge contributes a polynomial sum. For every
level z below the maximum, exactly the columns before the first one
to reach z+1 need correction. Transposing these prefixes gives another
rounded line with the same kind of weight and at most half the divisor.
"""


def solve(n, a, b, d, c, lower):
    """Sum P(x, floor((a*x+b)/d)) with coefficients in graded order."""
    if not n:
        return 0
    c0, c1, cy, c2, cxy, cyy, c3, cxxy, cxyy, cyyy, c4, g, h, i, j = c
    if n == 1:
        y = b // d
        return c0 + y*(cy + y*(cyy + y*(cyyy + y*j)))
    if n == 2:
        y, z = b//d, (a+b)//d
        return (2*c0 + c1 + c2 + c3 + c4 + y*(cy + y*(cyy + y*(cyyy + y*j)))
                + z*(cy+cxy+cxxy+g + z*(cyy+cxyy+h + z*(cyyy+i + z*j))))
    if not (g or h or i or j) and lower is not None:
        if not (cy or cxy or cyy or cxxy or cxyy or cyyy):
            s = n*(n-1)//2
            result = c0*n + c1*s + c3*s*s
            if c2 or c4:
                squares = s*(2*n-1)//3
                result += c2*squares + c4*(squares*(6*s-1)//5)
            return result
        result = lower(n, a, b, d, c[:10])
        if c4:
            result += c4 * (n*(n-1)*(2*n-1)*(3*n*(n-1)-1)//30)
        return result

    # Ordinary x moments. A narrow or exactly affine trace needs no strips.
    m = n - 1
    s1 = n*m//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    result = c0*n + c1*s1 + c2*s2 + c3*s3
    if c4:
        s4 = s2*(6*s1-1)//5
        result += c4*s4

    # Split off the nearest integer slope. Reflect a steep remainder
    # using floor(-z/d) = -floor((z+d-1)/d). The residual height is
    # monotone from zero, so a zero maximum certifies an affine trace.
    if d == 1:
        p, q, height = a, b, 0
    else:
        p, r = divmod(a, d)
        q, s = divmod(b, d)
        reverse = 2*r > d or (p == -1 and 2*r == d)
        if reverse:
            p += 1
            r, s = d-r, d-1-s
        height = (r*m+s)//d
    if height:
        if n <= 5:
            for x in range(n):
                y = (a*x+b)//d
                result += y*(cy + x*(cxy+x*(cxxy+x*g))
                             + y*(cyy+x*(cxyy+x*h) + y*(cyyy+x*i+y*j)))
            return result
        if not p and not (g or h or i or cxy or cxxy or cxyy) and d % r == 0:
            # Only pure y terms remain. If the residual slope is 1/width,
            # each level has that width except for the two cropped ends.
            # Power sums up to a signed endpoint extend by polynomial identity.
            width, skipped = d//r, s//r
            end = q-height if reverse else q+height
            lo, hi = (end+1, q+1) if reverse else (q, end)
            l1, r1 = lo*(lo-1)//2, hi*(hi-1)//2
            l2, r2 = l1*(2*lo-1)//3, r1*(2*hi-1)//3
            fourth = (r2*(6*r1-1)-l2*(6*l1-1))//5
            result += width*((r1-l1)*(cy+(r1+l1)*cyyy) + (r2-l2)*cyy + fourth*j)
            if skipped and q:
                result -= skipped*q*(cy + q*(cyy + q*(cyyy + q*j)))
            return result + (n+skipped-width*height)*end*(
                cy + end*(cyy + end*(cyyy + end*j)))
        k = 2*q-p
        q = q-height if reverse else q+height

    # First replace the residual floor by its maximum. The resulting
    # edge y = p*x+q can be summed immediately with the x moments above.
    # The coefficients t0,...,t3 come from (P(x,y)-P(x,0))/y.
    if not p:
        if q:
            result += q * (n*(cy + q*(cyy + q*(cyyy + q*j)))
                           + s1*(cxy + q*(cxyy + q*i))
                           + s2*(cxxy + q*h) + s3*g)
    else:
        t0 = cy + q*(cyy + q*(cyyy + q*j))
        t1 = cxy + q*(cxyy + q*i) + p*(cyy + q*(2*cyyy + 3*q*j))
        t2 = cxxy + q*h + p*(cxyy + 2*q*i + p*(cyyy + 3*q*j))
        t3 = g + p*(h + p*(i + p*j))
        if not c4:
            s4 = s2*(6*s1-1)//5
        result += (t0*(p*s1 + q*n) + t1*(p*s2 + q*s1)
                   + t2*(p*s3 + q*s2) + t3*(p*s4 + q*s3))
    if not height:
        return result

    # W(X,Y) = A + B*X + C*Y + 3*(D*X^2 + 2*E*X*Y + F*Y^2)
    #     + G*X^3 + 3*H*X^2*Y + 3*I*X*Y^2 + J*Y^3.
    # These coefficients follow by replacing x with (X-1)/2 in
    # the differences of y, y^2, y^3, y^4, respectively
    # 1, Y, (3*Y^2+1)/4 and (Y^3+Y)/2.
    G, H, I, J = 3*g, 2*h, 3*i, 12*j
    D, E, F = 2*cxxy-G, 2*(cxyy-h), 6*cyyy-I
    A = 24*cy - 12*cxy + 6*cxxy - G + F
    B = 12*(cxy-cxxy) + 3*G + I
    C = 24*cyy - 12*cxyy + 6*h + J
    if p:
        # Shear by replacing Y with Y+p*X in W.
        B += p*C
        e1 = E+p*F
        D, E = D+p*(E+e1), e1
        i1 = I+p*J
        h2 = H+p*(I+i1)
        G, H, I = G+p*(2*H+p*I+h2), h2, i1
    acc = 0
    sign = 1

    while True:
        # Correct the excess edge by summing prefixes of the omitted
        # rows z. The first x reaching z+1 is floor((d*z+d+r-1-s)/r).
        # In odd coordinates the strip weight now uses Y = p*X+k +/- Z.
        # The p*X part is already applied. Shift by k and exchange axes.
        # Forward strips must be subtracted. Reflected strips must be
        # added with the odd powers of Z negated.
        if height <= 2:
            # The last one or two prefixes can use odd moments directly.
            # The edge overshot in the forward case and undershot in reverse.
            tail = 0
            for z in range(height):
                length = (d*(z+1)+r-1-s)//r
                v = k-2*z-1 if reverse else k+2*z+1
                l2 = length*length
                tail += length * (A + v*(C+v*(3*F+v*J))
                                  + length*(B + 3*v*(2*E+v*I) + G*(2*l2-1))
                                  + (4*l2-1)*(D+v*H))
            acc += (8*sign if reverse else -8*sign)*tail
            return result + acc//192
        if k:
            f1 = F + k*J
            e2 = E + k*I
            A += k*(C + k*(2*F+f1))
            B += 3*k*(E+e2)
            C += 3*k*(F+f1)
            D, E, F = D+k*H, e2, f1
        if reverse:
            C, E, H, J = -C, -E, -H, -J
        else:
            sign = -sign
        B, C, D, F, G, H, I, J = C, B, F, D, J, I, H, G
        # Positive height ensures 0 < r <= d/2. Each descent at least
        # halves the divisor and keeps just one cubic and one accumulator.
        n, a, b, d = height, d, d+r-1-s, r
        p, r = divmod(a, d)
        q, s = divmod(b, d)
        reverse = 2*r > d
        if reverse:
            p += 1
            r, s = d-r, d-1-s
        height = (r*(n-1)+s)//d

        # y = p*x+q plus or minus floor((r*x+s)/d). Replace the floor
        # by its maximum height. At this edge 2*y = p*X + t.
        k = 2*q-p
        t = k - 2*height if reverse else k + 2*height

        # M_l = sum of X^l over X = 1,3,...,2*n-1.
        # At height w the sums of 1,Y,Y^2,Y^3 are w,w^2,
        # (4*w^3-w)/3,2*w^4-w^2. Thus for V = 2*w = p*X+t, eight
        # times the edge sum equals the sum of V times the cubic
        # U = 4*(A-F + (B-I)*X + 3*D*X^2 + G*X^3)
        #     + 2*V*(C-J + 6*E*X + 3*H*X^2) + 4*V^2*(F+I*X) + V^3*J.
        # Translate Y by p*X in the cubic. Retain intermediates so
        # the same products also construct U without interpolation.
        b1 = B + p*C
        d1, e1 = D + p*E, E + p*F
        d2 = d1 + p*e1
        g1, h1, i1 = G + p*H, H + p*I, I + p*J
        g2, h2 = g1 + p*h1, h1 + p*i1
        g3 = g2 + p*h2

        u0 = 4*(A-F) + t*(2*(C-J) + t*(4*F + t*J))
        u1 = 2*(B+b1-I-i1) + t*(4*(E+2*e1) + t*(I+3*i1))
        u2 = 4*(D+d1+d2) + t*(H+2*h1+3*h2)
        u3 = G + g1 + g2 + g3
        m1 = n*n
        m2 = n*(4*m1-1)//3
        m3 = m1*(2*m1-1)
        m4 = m2*(12*m1-7)//5
        acc += sign * (u0*(p*m1+t*n) + u1*(p*m2+t*m1)
                       + u2*(p*m3+t*m2) + u3*(p*m4+t*m3))
        B, D, E, G, H, I = b1, d2, e1, g3, h2, i1
        if not height:
            return result + acc//192
