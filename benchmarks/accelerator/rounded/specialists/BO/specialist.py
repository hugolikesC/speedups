"""Total cup volume in nanolitres divided by pi."""


def solve(n, a, b, d, c):
    # Generated cups cost (depth + step*x) * (floor((a*x+b)/d) - wall)^2.
    # The step is positive and 0 < a <= 960 < d.
    if not n:
        return 0
    depth, step = c[5], c[8]
    outer, b = divmod(b, d)
    radius = outer + c[4] // (2 * step)  # c[4] is -2 * step * wall
    h = (a * (n - 1) + b) // d
    last = radius + h
    total = n * (2 * depth + step * (n - 1)) // 2 * last * last
    if not h:
        return total

    # Start at the largest die. Remove each extra annulus from the prefix
    # before its first use. Prefix t has length floor((d*t+offset)/a).
    odd = 2 * radius + 1
    offset = d - b + a - 1
    if h <= 3:
        for t in range(h):
            length = (d * t + offset) // a
            total -= (odd + 2 * t) * length * (2 * depth + step * (length - 1)) // 2
        return total

    # The correction at x with prefix length y starts as
    # (odd+2x) * (depth*y + step*y*(y-1)/2). Use the closed basis
    # (A+Bx+Cx(x-1))*y + (D+Ex)*y(y-1)/2 + F*y(y-1)(y-2)/3.
    A, B, C = odd * depth, 2 * depth, 0
    D, E, F = odd * step, 2 * step, 0
    n, a, b, d = h, d, offset, a
    correction = 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        k = v + h

        # Sum six times the correction at the upper line y = u*x+k.
        sx = n * (n - 1) // 2
        sxx = sx * (2 * n - 1) // 3
        sy = u * sx + k * n
        sxy = u * sxx + k * sx
        sxxy = u * sx * sx + k * sxx
        syy = u * sxy + k * sy
        sxyy = u * sxxy + k * sxy
        syyy = u * sxyy + k * syy
        correction += (6 * (A * sy + B * sxy + C * (sxxy - sxy))
                       + 3 * (D * (syy - sy) + E * (sxyy - sxy))
                       + 2 * F * (syyy - 3 * syy + 2 * sy))
        if not h:
            return total - correction // 6

        # Subtract the one-step increase at y = u*x+v+t over x before
        # crossing t+1. Summation swaps the roles of t and prefix length.
        newD = -B - D * u - E * (u + v) - F * u * (u + 2 * v - 1)
        newF = -C - u * (E + F * u)
        A, B, C = -A - v * (D + F * (v - 1)), -D - 2 * F * v, -F
        D, E, F = newD, -E - 2 * F * u, newF
        n, a, b, d = h, d, d - b + a - 1, a
