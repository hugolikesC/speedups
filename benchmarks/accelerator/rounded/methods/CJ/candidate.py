"""Exact sums of cubic charges along a rounded linear sequence."""


def _heights(n, a, b, d):
    """Sum y alone. Exchange the two axes of the lattice below the line."""
    total = 0
    while n:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        pairs = n * (n - 1) // 2
        total += u * pairs + v * n
        if a == 0:
            break
        if a == 1 or a == d - 1:
            # For a descending unit step use -floor((x+d-1-b)/d).
            # The omitted first b entries in the rising case are all zero.
            up = a == 1
            q, tail = divmod(n + (b if up else d - 1 - b), d)
            extra = q * tail + d * q * (q - 1) // 2
            return total + (extra if up else pairs - extra)
        # If a*n+b = d*q+r, counting from the right yields q strips
        # with widths floor((d*t+r)/a), including a possible zero width.
        n, b = divmod(a * n + b, d)
        a, d = d, a
    return total


def _line(n, u, v, A, B, C, D, E, F):
    """Sum y*(A+B*x+C*x²+y*(D+E*x+F*y)) for the exact line y=u*x+v."""
    if not (u or v):
        return 0
    s = n * (n - 1) // 2
    t = s * (2 * n - 1) // 3
    high = 0
    if C or E or F:
        D += v * F
        E += u * F
        B += v * E
        high = (C + u * E) * (u * s * s + v * t)
    return high + (A + v * D) * (u * s + v * n) + (B + u * D) * (u * t + v * s)


def solve(n, a, b, d, c):
    """Sum c in degree order 1, x, y, x², xy, y², x³, x²y, xy², y³."""
    if n == 0:
        return 0
    p, q, A, r, B, D, s, C, E, F = c
    if n <= 2:
        y = b // d
        first = p + y * (A + y * (D + y * F))
        if n == 1:
            return first
        y = (a + b) // d
        return first + p + q + r + s + y * (A + B + C + y * (D + E + y * F))

    pairs = n * (n - 1) // 2
    base = p * n + (q + s * pairs) * pairs
    if r:
        base += r * (pairs * (2 * n - 1) // 3)
    if not a or d == 1:
        return base + _line(n, a // d, b // d, A, B, C, D, E, F)
    if not (B or C or D or E or F):
        return base + A * _heights(n, a, b, d) if A else base

    # Each strip sum remains integer-valued of degree at most three.
    # Six clears all denominators in the monomial basis, even after swaps.
    A, B, C, D, E, F = 6 * A, 6 * B, 6 * C, 6 * D, 6 * E, 6 * F
    total, sign = 0, 1
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        step = 1
        if 2 * a > d:
            # y = u*x + v + step*floor((a*x+b)/d) after reflection.
            # Subtracting one in the intercept preserves ties.
            a, b, u, step = d - a, d - 1 - b, u + 1, -1
        h = (a * (n - 1) + b) // d
        total += sign * _line(n, u, v + step * h, A, B, C, D, E, F)
        if not h:
            break

        # From the full height subtract the missing part of each strip.
        # At level t its length is L=floor((d*t+d-b+a-1)/a).
        # Sum P(x,u*x+v+step*(t+1)) - P(x,u*x+v+step*t) over x<L.
        # The resulting polynomial in (t,L) has the same six-term shape.
        z = 2 * v + step
        if C or E or F:
            # At t=0 the difference is step*(m0+m1*x+m2*x²).
            # Prefixing in x gives cubic, quadratic and linear terms in L.
            triple = 3 * F
            linear = 2 * D + triple * z
            Enew = E + u * triple
            m2 = C + u * (E + Enew)
            m1 = B + z * E + u * linear
            m0 = A + z * D + F + v * (v + step) * triple
            F = step * (m2 // 3)
            D = step * ((m1 - m2) // 2)
            A = step * m0 - D - F
            B, C, E = linear - Enew, step * triple, Enew
        else:
            newD = step * (B // 2 + u * D)
            A, B, D = step * (A + z * D) - newD, 2 * D, newD

        sign = -sign
        offset = d - b + a - 1
        if h == 1:
            length = offset // a
            total += sign * length * (A + length * (D + length * F))
            break
        if a == 1:
            # Unit residuals give exact affine strip lengths, including
            # the last strip when its boundary lands on an integer.
            total += sign * _line(h, d, d - b, A, B, C, D, E, F)
            break
        n, a, b, d = h, d, offset, a
    return base + total // 6
