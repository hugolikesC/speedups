"""Exact quartic totals over signed affine floors.

Carry the cubic forward difference in y between reductions. Each strip
update is an affine substitution followed by an exchange of axes. The cost
on each straight edge follows from the factorial formula for the discrete
primitive. This keeps the scale factor at 12 throughout the reductions.
"""


def solve(n, a, b, d, c, lower):
    """Sum c(x, floor((a*x+b)/d)) for 0 <= x < n."""
    if not n:
        return 0
    c0, c1, A, c2, B, E, c3, C, F, H, c4, D, G, I, J = c
    if n <= 3:
        y = b // d
        value = c0 + y * (A + y * (E + y * (H + y * J)))
        if n == 1:
            return value
        y = (a + b) // d
        value += c0 + c1 + c2 + c3 + c4 + y * (A + B + C + D
                 + y * (E + F + G + y * (H + I + y * J)))
        if n == 2:
            return value
        y = (2 * a + b) // d
        return (value + c0 + 2 * c1 + 4 * c2 + 8 * c3 + 16 * c4
                + y * (A + 2 * B + 4 * C + 8 * D
                       + y * (E + 2 * F + 4 * G + y * (H + 2 * I + y * J))))

    # A pure x^4 term does not increase the order of the strip problem.
    if not (D or G or I or J):
        if not c4:
            return lower(n, a, b, d, c[:10])
        t = n * (n - 1) // 2
        s = t * (2 * n - 1) // 3
        extra = c4 * (s * (6 * t - 1) // 5)
        if not (A or B or C or E or F or H):
            return extra + n * c0 + t * c1 + s * c2 + t * t * c3
        return extra + lower(n, a, b, d, c[:10])

    # Use the closer integral slope u. Then y = u*x+v +/- f(x)
    # with f(x) = floor((a*x+b)/d) nondecreasing from 0 to h, a <= d/2.
    # Reflection uses floor(-w/d) = -floor((w+d-1)/d) for integer w.
    u, a = divmod(a, d)
    v, b = divmod(b, d)
    reflected = 2 * a > d
    if reflected:
        u, a, b = u + 1, d - a, d - 1 - b
    h = (a * (n - 1) + b) // d
    r = v - h if reflected else v + h

    # Evaluate the initial straight edge y = u*x+r directly. This also
    # finishes integral slopes and flat residuals before any basis change.
    t = n * (n - 1) // 2
    s = t * (2 * n - 1) // 3
    p = t * t
    answer = n * c0 + t * c1 + s * c2 + p * c3
    if c4 or u:
        q = s * (6 * t - 1) // 5
        answer += q * c4
    if u:
        g, k = H + r * J, I + u * J
        e, f, i = E + r * g, F + u * g + r * k, G + u * k
        answer += ((A + r * e) * (r * n + u * t)
                   + (B + r * f + u * e) * (r * t + u * s)
                   + (C + r * i + u * f) * (r * s + u * p)
                   + (D + u * i) * (r * p + u * q))
    elif r:
        answer += r * (n * (A + r * (E + r * (H + r * J)))
                       + t * (B + r * (F + r * I)) + s * (C + r * G) + p * D)
    if not h:
        return answer

    # Delta(x,w) = P(x,w+1)-P(x,w) = U(x)+V(x)w+W(x)w^2+Jw^3
    # where U=A+Bx+Cx^2+Dx^3, V=E+Fx+Gx^2, W=H+Ix.
    A, B, C = A + E + H + J, B + F + I, C + G
    E, F, G = 2 * E + 3 * H + 4 * J, 2 * F + 3 * I, 2 * G
    H, I, J = 3 * H + 6 * J, 3 * I, 4 * J
    answer *= 12
    positive = True

    while True:
        # Level 0<=z<h is missing where f(x)<=z, equivalently x<L(z),
        # L(z) = floor((d*z+d-b+a-1)/a). Subtract Delta(x,u*x+v+z)
        # there, or add Delta(x,u*x+v-1-z) for a reflected residual.
        # The new cost is a prefix in x. Its forward difference at (z,x)
        # is precisely that substituted Delta, with sign tracked separately.
        offset = d - b + a - 1
        if reflected:
            v -= 1
        else:
            positive = not positive

        # Translate w by v, then shear by u*x. Both operations vanish
        # on a line already in the positive reduced range.
        if v:
            vj, vi = v * J, v * I
            w0 = H + 3 * vj
            A += v * (E + v * (H + vj))
            B += v * (F + vi)
            C += v * G
            E += v * (H + w0)
            F += 2 * vi
            H = w0
        if u:
            uj, uh = u * J, u * H
            B += u * E
            C += u * (F + uh)
            D += u * (G + u * (I + uj))
            F += 2 * uh
            w1 = I + 3 * uj
            G += u * (I + w1)
            I = w1
        if reflected:
            E, F, G, J = -E, -F, -G, -J

        # Finish one or two remaining strips by summing their cubics
        # at z=0 and, if needed, z=1. The lengths can be very different.
        if h <= 2:
            length = offset // a
            t = length * (length - 1) // 2
            tail = length * A + t * (B + t * D) + (t * (2 * length - 1) // 3) * C
            if h == 2:
                length = (offset + d) // a
                t = length * (length - 1) // 2
                tail += (length * (A + E + H + J) + t * (B + F + I + t * D)
                         + (t * (2 * length - 1) // 3) * (C + G))
            return answer // 12 + (tail if positive else -tail)

        # Exchange axes so z becomes the new index. A and F stay put.
        B, C, D, E, G, H, I, J = E, H, J, B, I, C, G, D

        # h>0 implies a>0. Each new denominator is at most half the old
        # one, so even rapidly changing levels take logarithmically many steps.
        n, a, b, d = h, d, offset, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        reflected = 2 * a > d
        if reflected:
            u, a, b = u + 1, d - a, d - 1 - b
        h = (a * (n - 1) + b) // d
        r = v - h if reflected else v + h

        # The new cost vanishes at y=0. Its polynomial primitive, valid
        # also at negative y, follows by summing 1,w,w^2,w^3.
        # 12P = y * (12U + (y-1)*(6V + (4y-2)W + 3y(y-1)J)).
        # Fold in the affine edge from inside out, leaving y as a factor.
        m = r - 1
        j = 3 * J
        g, k = 4 * H + m * j, 4 * I + u * j
        e = 6 * E - 2 * H + r * g
        f = 6 * F - 2 * I + u * g + r * k
        i = 6 * G + u * k
        t = n * (n - 1) // 2
        s = t * (2 * n - 1) // 3
        p = t * t
        q = s * (6 * t - 1) // 5
        edge = ((12 * A + m * e) * (r * n + u * t)
                + (12 * B + m * f + u * e) * (r * t + u * s)
                + (12 * C + m * i + u * f) * (r * s + u * p)
                + (12 * D + u * i) * (r * p + u * q))
        answer = answer + edge if positive else answer - edge
        if not h:
            return answer // 12
