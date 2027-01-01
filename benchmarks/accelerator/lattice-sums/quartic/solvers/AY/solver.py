"""Exact degree-four sums by reversing the roles of levels and positions.

After removing an affine part u*x+v, the residual floor rises from zero
to h. Charge the top line u*x+v+h everywhere. For each missing level z+1
subtract the increase from z to z+1 over the prefix before its crossing.
The prefix length is another rounded line, now in z. Reflect the original
line when needed so the next denominator is at most half as large.

The difference lowers degree by one and a prefix sum raises it by one.
Every correction contains the prefix length as a factor. Ten coefficients
therefore suffice after processing the terms independent of y. Fixed
integer scaling keeps the entire transpose free of rational arithmetic.
"""


def _affine(n, u, v, c):
    """Substitute y=u*x+v by Horner's rule before summing powers of x."""
    t = n * (n - 1) // 2
    s = t * (2*n - 1) // 3
    fourth = s * (6*t - 1) // 5
    if not u:
        p = c[0] + v*(c[2] + v*(c[5] + v*(c[9] + v*c[14])))
        q = c[1] + v*(c[4] + v*(c[8] + v*c[13]))
        r = c[3] + v*(c[7] + v*c[12])
        return n*p + t*(q + t*(c[6] + v*c[11])) + s*r + fourth*c[10]
    if not v:
        p = c[1] + u*c[2]
        q = c[3] + u*(c[4] + u*c[5])
        r = c[6] + u*(c[7] + u*(c[8] + u*c[9]))
        z = c[10] + u*(c[11] + u*(c[12] + u*(c[13] + u*c[14])))
        return n*c[0] + t*(p + t*r) + s*q + fourth*z

    f, g = c[9] + v*c[14], c[13] + u*c[14]
    h, i, j = c[5] + v*f, c[8] + u*f + v*g, c[12] + u*g
    p, q = c[2] + v*h, c[4] + u*h + v*i
    r, z = c[7] + u*i + v*j, c[11] + u*j
    return (n*(c[0] + v*p) + t*(c[1] + u*p + v*q)
            + s*(c[3] + u*q + v*r) + t*t*(c[6] + u*r + v*z)
            + fourth*(c[10] + u*z))


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    if n <= 2:
        y = b // d
        value = c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
        if n == 1:
            return value
        y = (a+b) // d
        return (value + c[0] + c[1] + c[3] + c[6] + c[10]
                + y*(c[2]+c[4]+c[7]+c[11]
                     + y*(c[5]+c[8]+c[12] + y*(c[9]+c[13]+y*c[14]))))
    if not (c[11] or c[12] or c[13] or c[14]):
        result = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n * (n - 1) // 2
            result += c[10] * (t * (2*n - 1) * (6*t - 1) // 15)
        return result

    u, a = divmod(a, d)
    v, b = divmod(b, d)
    # A single integer slope suffices whenever the residual stays in [0,d).
    if a*(n-1) + b < d:
        return _affine(n, u, v, c)
    if (d-a)*(n-1) <= b:
        return _affine(n, u+1, v, c)

    t = n * (n - 1) // 2
    answer = n*c[0] + t*(c[1] + t*c[6])
    if c[3] or c[10]:
        s = t * (2*n - 1) // 3
        answer += s*c[3] + c[10]*(s*(6*t - 1)//5)
    answer *= 12

    # P(x,y) is the remaining charge scaled by 12, represented as
    # y*(A + 2B*x + C*y + 6D*x² + 6E*xy + 2F*y²
    #      + 4G*x³ + 6H*x²y + 4I*xy² + J*y³).
    A, B, C = 12*c[2], 6*c[4], 12*c[5]
    D, E, F = 2*c[7], 2*c[8], 6*c[9]
    G, H, I, J = 3*c[11], 2*c[12], 3*c[13], 12*c[14]

    while True:
        if a + a > d:
            # -floor(z/d) = floor((d-1-z)/d). Flip odd powers of y.
            u, a = -u-1, d-a
            v, b = -v, d-1-b
            A, B, D, F, G, I = -A, -B, -D, -F, -G, -I

        h = (a*(n-1) + b) // d
        top = v + h
        pairs = n * (n-1)
        twice = 2*n - 1
        if u:
            # Shear y by u*x. Keep the new coefficients containing y
            # and immediately sum P(x,u*x), the terms without y.
            B1 = B + u*C
            E1 = E + u*F
            mid = D + u*E
            D1 = mid + u*E1
            I1 = I + u*J
            step = u*I
            H1 = H + step + u*I1
            G1 = G + u*(2*H + H1 + step)

            s = pairs * twice // 6
            fourth = s * (3*pairs - 1) // 5
            answer += u * ((pairs//2)*(A + pairs*(D + mid + D1))
                           + s*(B + B1) + fourth*(2*(G + G1) - u*(H1-H)))
            B, D, E, G, H, I = B1, D1, E1, G1, H1, I1

        # The remaining upper edge is horizontal after the shear.
        if top:
            p = A + top*(C + top*(2*F + top*J))
            q = B + top*(3*E + 2*top*I)
            answer += top * (n*p + pairs*(q + twice*(D + top*H) + pairs*G))
        if not h:
            return answer // 12

        # For level z+1, the first crossing is L=(d*z+d-b+a-1)//a.
        # Write P(x,v+z+1)-P(x,v+z) as K0+2*K1*x+6*K2*x²+4*G*x³.
        # The constant terms of K0,K1,K2 in z follow directly.
        w = 2*v + 1
        r = 2*v*(v+1)
        m = 3*r + 2
        k0 = A + w*(C + (r+1)*J) + m*F
        k1 = B + 3*w*E + m*I
        k2 = D + w*H
        offset = d - b + a - 1

        # Summing over x<L gives
        # L*K0 + L*(L-1)*(K1 + (2*L-1)*K2 + L*(L-1)*G).
        if h <= 2:
            length = offset // a
            pair = length * (length-1)
            answer -= length*k0 + pair*(k1 + (2*length-1)*k2 + pair*G)
            if h == 2:
                length = (offset + d) // a
                pair = length * (length-1)
                k0 += 2*(C + 3*w*F + m*J) + 6*(F + w*J) + 4*J
                k1 += 6*(E + (w+1)*I)
                k2 += 2*H
                answer -= length*k0 + pair*(k1 + (2*length-1)*k2 + pair*G)
            return answer // 12

        # K0 gains 2*lin*z + 6*quad*z² + 4*J*z³, K1 gains
        # 6*cross*z + 6*I*z² and K2 gains 2*H*z. Collect the negative
        # prefix above in the original basis with (x,y) replaced by (z,L).
        lin, quad, cross = C + 3*w*F + m*J, F + w*J, E + w*I
        A, B, C = k1-k0-k2, 3*cross-lin-H, 3*k2-k1-G
        D, E, F = I-quad, H-cross, G-k2
        G, H, I, J = -J, -I, -H, -G
        u, rem = divmod(d, a)
        v, b = divmod(offset, a)
        n, d, a = h, a, rem
