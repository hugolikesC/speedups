"""Quartic floor sums by transposing a cubic array of unit increments.

Keep F(x,j) = P(x,j+1)-P(x,j), so P(x,w)-P(x,0) is the signed sum of
F(x,j) up to w. After removing the affine part of the slope, fill the
remaining staircase to its last height. Each missing row is a prefix of
columns. Transposing these rows turns the next unit increment into a
substitution in F, with no interpolation or rational coefficients.

The residual slope is reflected when it exceeds half the divisor. Its
numerator becomes the next divisor, giving logarithmic work and a fixed
number of live integers regardless of the number of positions or levels.
"""


def solve(n, a, b, d, c, lower):
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y*(c[2] + y*(c[5] + y*(c[9] + y*c[14])))
    if not (c[11] or c[12] or c[13] or c[14]) and lower is not None:
        ans = lower(n, a, b, d, c[:10])
        if c[10]:
            t = n*(n-1)//2
            ans += c[10] * (t*(2*n-1)*(6*t-1)//15)
        return ans
    if n <= 3:
        ans = 0
        for x in range(n):
            y = (a*x + b)//d
            ans += (c[0] + x*(c[1] + x*(c[3] + x*(c[6] + x*c[10])))
                    + y*(c[2] + x*(c[4] + x*(c[7] + x*c[11]))
                         + y*(c[5] + x*(c[8] + x*c[12])
                              + y*(c[9] + x*c[13] + y*c[14]))))
        return ans

    # Sums of x through x**4. Only the original P has a pure x part.
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    cube = t*t
    fourth = s*(6*t-1)//5
    ans = n*c[0] + t*c[1] + s*c[3] + cube*c[6] + fourth*c[10]
    first = True
    subtract = False
    while True:
        u, r = divmod(a, d)
        v, rem = divmod(b, d)
        reflect = r+r > d
        if reflect:
            u += 1
            r, rem = d-r, d-1-rem
        # y = u*x + v +/- z with z = floor((r*x+rem)/d).
        # Replace z by its maximum height. The filled edge is w=u*x+k.
        height = (r*(n-1) + rem)//d
        k = v-height if reflect else v+height
        if not u:
            # Horizontal edges can occur only before the first transpose.
            if k:
                ans += k * (n*(c[2]+k*(c[5]+k*(c[9]+k*c[14])))
                            + t*(c[4]+k*(c[8]+k*c[13]))
                            + s*(c[7]+k*c[12]) + cube*c[11])
        else:
            # W_i is the sum of x**i * w. Each multiplication by w
            # combines two adjacent moments, shortening the row by one.
            w0, w1 = k*n + u*t, k*t + u*s
            w2, w3 = k*s + u*cube, k*cube + u*fourth
            if first:
                # Use the original coefficients directly. An affine line
                # stops here without even constructing the increment array.
                ans += w0*c[2] + w1*c[4] + w2*c[7] + w3*c[11]
                high = c[14] or c[13] or c[9]
                if high or c[12] or c[8] or c[5]:
                    q0, q1, q2 = k*w0+u*w1, k*w1+u*w2, k*w2+u*w3
                    ans += q0*c[5] + q1*c[8] + q2*c[12]
                    if high:
                        z0, z1 = k*q0+u*q1, k*q1+u*q2
                        ans += z0*c[9] + z1*c[13] + (k*z0+u*z1)*c[14]
            else:
                # Signed power sums over j < w are polynomial identities,
                # including for w < 0. Q, Z and the final difference give
                # respectively 2, 6 and 16 times the first three sums.
                edge = A*w0 + B*w1 + C*w2 + D*w3
                if E or F or G or H or I or J:
                    p = k-1
                    q0, q1, q2 = p*w0+u*w1, p*w1+u*w2, p*w2+u*w3
                    edge += (E*q0 + F*q1 + G*q2)//2
                    if H or I or J:
                        p, m = k+k-1, u+u
                        z0, z1 = p*q0+m*q1, p*q1+m*q2
                        edge += (H*z0 + I*z1)//6
                        if J:
                            edge += J*((p*z0 + m*z1 - q0)//16)
                ans += -edge if subtract else edge
        if not height:
            return ans

        if first:
            # F(x,j) = A+Bx+Cx²+Dx³ + (E+Fx+Gx²)j + (H+Ix)j² + Jj³.
            A = c[2] + c[5] + c[9] + c[14]
            B = c[4] + c[8] + c[13]
            C, D = c[7]+c[12], c[11]
            E = 2*c[5] + 3*c[9] + 4*c[14]
            F, G = 2*c[8]+3*c[13], 2*c[12]
            H, I, J = 3*c[9]+6*c[14], 3*c[13], 4*c[14]
            first = False

        # For z <= j < height, remove F(x,u*x+v+j). On reflection
        # add F(x,u*x+v-1-j) instead. Translate, then shear using
        # successive Horner updates to obtain the binomial coefficients.
        shift = v - reflect
        if shift:
            h = shift*J
            H += h
            E += shift*H
            A += shift*E
            H += h
            E += shift*H
            H += h
            f = shift*I
            F += f
            B += shift*F
            F += f
            C += shift*G
        if u:
            h = u*J
            I += h
            G += u*I
            D += u*G
            I += h
            G += u*I
            I += h
            f = u*H
            F += f
            C += u*F
            F += f
            B += u*E

        # z <= j exactly on the first floor((d*j+b')/r) columns.
        b = d - rem + r - 1
        if not reflect:
            subtract = not subtract
        if height == 1:
            length = b//r
            pairs = length*(length-1)//2
            edge = A*length + B*pairs + C*(pairs*(2*length-1)//3) + D*pairs*pairs
            return ans-edge if subtract else ans+edge
        if reflect:
            E, F, G, J = -E, -F, -G, -J
        B, C, D, E, G, H, I, J = E, H, J, B, I, C, G, D
        n, a, d = height, d, r
        t = n*(n-1)//2
        s = t*(2*n-1)//3
        cube = t*t
        fourth = s*(6*t-1)//5
