"""Sum squared pin distances for the generated descending beam edge."""


def solve(n, a, b, d, c):
    # Only the constant, x, y, x² and y² terms occur. The stop index
    # descends because -d < a < 0. Both signs of the starting height work.
    if not n:
        return 0
    top, rem = divmod(b, d)
    bottom = (a * (n - 1) + b) // d
    t = n * (n - 1) // 2
    total = n * (c[0] + bottom * (c[2] + c[5] * bottom))
    total += c[1] * t + c[3] * (t * (2 * n - 1) // 3)
    if top == bottom:
        return total

    # Above the bottom, level top-i includes x=0 through
    # floor((rem+d*i)/(-a)). Weight that count by the change in cost
    # from level top-i-1 to level top-i.
    A, B, C = c[2] + c[5] * (2 * top - 1), -c[5], 0
    n, a, b, d = top - bottom, d, rem - a, -a

    # The remaining charge is (A + 2*B*x + C*y)*y for y=floor((a*x+b)/d).
    while n > 2:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        w = v + h
        t = n * (n - 1) // 2
        squares = t * (2 * n - 1) // 3
        total += (A + C*w) * (u*t + w*n) + (2*B + C*u) * (u*squares + w*t)
        if not h:
            return total

        # The line u*x+w overcharges strip i on a prefix of length L.
        # Subtract (A+C*(2*v+2*i+1))*L + (B+C*u)*L*(L-1).
        slope = B + C*u
        A, B, C = slope - A - C*(2*v+1), -C, -slope
        n, a, b, d = h, d, d - b + a - 1, a

    y = b // d
    total += y * (A + C*y)
    if n == 2:
        y = (a + b) // d
        total += y * (A + 2*B + C*y)
    return total
