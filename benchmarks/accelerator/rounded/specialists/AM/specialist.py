"""Squared pixel distances along a descending oblique grid stroke."""


def solve(n, a, b, d, c):
    if not n:
        return 0

    # Here -d < a < 0 and the screen geometry gives an even xy coefficient.
    # Write the row as its initial value minus a nonnegative rounded drop z.
    base, r = divmod(b, d)
    initial = c[0] + base * (c[2] + base * c[5])
    if n == 1:
        return initial
    a, b = -a, d - 1 - r
    tri = n * (n - 1) // 2
    total = n * initial
    total += tri * (c[1] + base * c[4]) + c[3] * (tri * (2*n - 1) // 3)

    # The remaining charge is f*z + 2*g*x*z + h*z².
    f, g, h = -c[2] - 2*base*c[5], -c[4] // 2, c[5]
    while True:
        top = a * (n - 1) + b
        if top < d:
            return total
        if top < 3*d:
            # Each of the last one or two levels covers a suffix of columns.
            k = 1 + (top - d) // a
            total += k * (f + g*(2*n - 1 - k) + h)
            if top >= 2*d:
                k = 1 + (top - 2*d) // a
                total += k * (f + g*(2*n - 1 - k) + 3*h)
            return total

        # At level height-t the suffix length is L = 1 + (d*t+r)//a.
        # Twice the sum of its column indices is L*(2*n-1-L).
        height, r = divmod(top, d)
        f += g*(2*n - 1) + h*(2*height - 1)
        g, h = -h, -g

        # Split L into u*t+v plus a new rounded drop with smaller denominator.
        u, rem = divmod(d, a)
        v, b = divmod(r, a)
        v += 1
        n, a, d = height, rem, a
        tri = n * (n - 1) // 2
        sq = tri * (2*n - 1) // 3
        offset, next_g = v*h, g + u*h
        total += (f + offset) * (u*tri + v*n) + (g + next_g) * (u*sq + v*tri)
        f += 2*offset
        g = next_g
