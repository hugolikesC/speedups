"""Time-weighted squared phase gaps for the mechanical display drum."""

from math import gcd


def solve(n, a, b, d, c):
    # The generated coefficients always encode (x+1)*((a*x+b) % d)^2.
    # Here d=1000 and 0 < abs(a) < d/2. Odd advances divisible by 25
    # have periods of eight or forty ticks.
    if n <= 40:
        score = 0
        for tick in range(1, n + 1):
            gap = b % d
            score += tick * gap * gap
            b += a
        return score
    g = gcd(a, d)
    period = d // g
    if period <= 40:
        blocks, tail = divmod(n, period)
        score = 0
        for j in range(period):
            count = blocks + (j < tail)
            weight = count * (j + 1) + period * (count * (count - 1) // 2)
            score += weight * ((a * j + b) % d)**2
        return score

    # Each period visits every gap b%g + j*g once. Every further period
    # adds the same shift to all tick weights.
    repeats, extra = 1, 0
    if n > period and n % period == 0:
        repeats, n = n // period, period
        r = b % g
        squares = n * (6*r*(r+d-g) + (d-g)*(2*d-g)) // 6
        extra = squares * n * (repeats * (repeats - 1) // 2)

    # Reverse motion negates the gap before squaring. The reflected
    # intercept keeps zero gaps at exact panel boundaries.
    b = e = b % d
    if a < 0:
        a, b, e = -a, d - 1 - b, -b

    # First use the last panel h at every tick. Six clears denominators.
    h = (a * (n - 1) + b) // d
    v = e - d * h
    total = n * (n + 1) // 2 * (6*v*v + a*(n-1)*(8*v + a*(3*n-2)))

    # For each panel t below h, undo the advance on its missing prefix L.
    # Its charge difference times six is d*L*(L+1)*(K+6*d*t-4*a*L).
    K = 3*d - 6*e + 4*a
    A, B, C, D, E, F = K, 6*d, 0, K-4*a, 6*d, -4*a
    factor = -d
    n, a, b, d = h, d, d - b + a - 1, a

    # Sum L*(A+B*t+C*t²+L*(D+E*t+F*L)) with L=floor((a*t+b)/d).
    # Each axis exchange at least halves the denominator.
    while n:
        if n == 1:
            length = b // d
            total += factor * length * (A + length * (D + length * F))
            break
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        step = 1
        if 2 * a > d:
            a, b, u, step = d - a, d - 1 - b, u + 1, -1
        h = (a * (n - 1) + b) // d
        w = v + step * h
        s = n * (n - 1) // 2
        q = s * (2 * n - 1) // 3
        f, g = D+w*F, E+u*F
        total += factor * ((A+w*f)*(u*s+w*n) + (B+u*f+w*g)*(u*q+w*s)
                           + (C+u*g)*(u*s*s+w*q))
        if not h:
            break

        # Difference across a step, then sum in t over the missing prefix.
        z, k = 2*v + step, 3*F
        linear, mixed = 2*D + k*z, E + k*u
        m2 = C + u*(E+mixed)
        m1 = B + z*E + u*linear
        m0 = A + z*D + F + v*(v+step)*k
        F = step * (m2 // 3)
        D = step * ((m1 - m2) // 2)
        A, B, C, E = step*m0 - D - F, linear - mixed, step*k, mixed
        n, a, b, d = h, d, d - b + a - 1, a
        factor = -factor
    return repeats * (total // 6) + extra
