"""Exact cubic charges with a floor-rounded quantity of either slope."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    # Separate the pure x polynomial. The rest factors as
    # y * (p + q*x + r*x*x + s*y + t*x*y + u*y*y).
    c0, c1, p, c3, q, s, c6, r, t, u = c
    if n <= 2:
        y = b // d
        first = c0 + y * (p + y * (s + y * u))
        if n == 1:
            return first
        y = (a + b) // d
        return first + c0 + c1 + c3 + c6 + y * (p + q + r + y * (s + t + y * u))

    sx = n * (n - 1) // 2
    sxx = sx * (2 * n - 1) // 3
    total = n * c0 + sx * (c1 + sx * c6) + sxx * c3
    linear = not (q or r or s or t or u)
    if linear and not p:
        return total

    scale = 1
    while True:
        # Use the nearest integer slope. Reflect a negative remainder via
        # floor((b-a*x)/d) = -floor((a*x+d-1-b)/d), preserving exact ties.
        k, a = divmod(a, d)
        v, b = divmod(b, d)
        if a + a > d:
            k += 1
            a, b, sign = d - a, d - 1 - b, -1
        else:
            sign = 1
        # Now y = k*x + v + sign*z, with 0 <= z <= h.
        h = (a * (n - 1) + b) // d if a else 0
        w = v + sign * h

        # A lone charge per rounded unit stays linear after transposition.
        if linear:
            total += p * (k * sx + w * n)
            if not h:
                return total
            p = -sign * p
            offset = d - b + a - 1
            if h == 1:
                return total + p * (offset // a)
            n, a, b, d = h, d, offset, a
            sx = n * (n - 1) // 2
            continue

        # Start with the line z=h. The inner quadratic in x has three
        # coefficients, weighted by sums of y, x*y and x*x*y on this line.
        if k:
            ku = k * u
            total += ((p + w * (s + w * u)) * (w * n + k * sx)
                      + (q + k * s + w * (t + 2 * ku)) * (w * sx + k * sxx)
                      + (r + k * (t + ku)) * (w * sxx + k * sx * sx))
        elif w:
            total += w * ((p + w * (s + w * u)) * n + (q + w * t) * sx + r * sxx)
        if not h:
            break

        # Coefficients of z, xz, x^2 z, z^2, x z^2 and z^3 respectively.
        D = s + 3 * v * u
        E = t + 3 * k * u
        A = sign * (p + v * (s + D))
        B = sign * (q + 2 * (k * D + v * t))
        C = sign * (r + k * (t + E))
        F = sign * u

        # Level j+1 was overcharged on [0,L), L=(d*j+offset)//a.
        # A lone transition needs only one quadratic prefix.
        offset = d - b + a - 1
        if h == 1:
            length = offset // a
            tri = length * (length - 1) // 2
            total -= length * (A + D + F) + tri * (B + E) + C * (tri * (2 * length - 1) // 3)
            break

        # Scale once. Then r and t stay divisible by 3, so 3 divides C.
        # C-B-E has the parity of q+r+t since k*k-k is even. Initially
        # scaled by six, q+r+t becomes -2*D-6*F and stays even.
        if scale == 1:
            scale = 6
            total *= 6
            A, B, C, D, E, F = 6*A, 6*B, 6*C, 6*D, 6*E, 6*F

        # Subtract the extra charge for level j+1 on the first L indices.
        # It sums (A+B*x+C*x*x)+(2*j+1)*(D+E*x)+(3*j*j+3*j+1)*F.
        # The new variables are (j,L) with at most half the old denominator.
        u = -C // 3
        s = (C - B - E) // 2
        p = -A - D - F - s - u
        q, r, t = E - 2*D - 3*F, -3*F, -E
        n, a, b, d = h, d, offset, a
        sx = n * (n - 1) // 2
        sxx = sx * (2 * n - 1) // 3

    return total // scale
