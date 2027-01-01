"""Sum a cubic in x and a rounded affine value using six coefficient slots."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    base, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if n == 1:
        t = b // d
        return base + t * (y + t * (yy + t * yyy))

    # Only the first problem has terms independent of the rounded value.
    s = n * (n - 1) // 2
    total = n * base + s * x
    if xx:
        total += xx * (s * (2 * n - 1) // 3)
    if xxx:
        total += xxx * s * s

    cubic = xxy or xyy or yyy
    if not (cubic or xy or yy):
        if not y:
            return total
        # Reverse the order of both axes. Each occupied level contributes
        # one suffix length, again a rounded line with swapped slope terms.
        count = 0
        while True:
            u, a = divmod(a, d)
            v, b = divmod(b, d)
            count += u * s + v * n
            top = a * n + b
            if top < d:
                return total + y * count
            n, b = divmod(top, d)
            a, d = d, a
            s = n * (n - 1) // 2

    # Bk(z) denotes the falling binomial polynomial. In order, the six
    # slots multiply y, x*y, B2(y), B2(x)*y, x*B2(y) and B3(y).
    A = y + yy + yyy
    B = xy + xxy + xyy
    C = 2 * yy + 6 * yyy
    D, E, F = 2 * xxy, 2 * xyy, 6 * yyy
    positive = True
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        w = v + h

        # First charge every position for the top line Y = u*x + w.
        # m, xm, xxm are the sums of Y, x*Y and x*x*Y.
        squares = s * (2 * n - 1) // 3
        m = u * s + w * n
        xm = u * squares + w * s
        pairs = (u * xm + (w - 1) * m) // 2
        charge = A * m + B * xm + C * pairs
        if cubic:
            xxm = u * s * s + w * squares
            xpairs = (u * xxm + (w - 1) * xm) // 2
            triples = (u * xpairs + (w - 2) * pairs) // 3
            charge += D * ((xxm - xm) // 2) + E * xpairs + F * triples
        total += charge if positive else -charge
        if not h:
            return total

        # Subtract the missing increments below that top line. For level t
        # their x range ends just before L = (d*t + d-b+a-1)//a.
        # Difference in y lowers its binomial order. Summing over x raises
        # the x order by one, leaving the same six slots in variables t,L.
        if cubic:
            next_b = C + v * F
            next_e = E + u * F
            A += v * (C + next_b - F) // 2
            C = B + u * next_b + (u + v) * E + F * u * (u - 1) // 2
            B = next_b
            D, F = F, D + u * (E + next_e)
            E = next_e
        else:
            A += C * v
            B, C = C, B + u * C
        b = d - b + a - 1
        if h == 1:
            # Only t = 0 remains, so the three terms containing t vanish.
            length = b // a
            pairs = length * (length - 1) // 2
            missing = A * length + C * pairs
            if cubic:
                missing += F * (pairs * (length - 2) // 3)
            return total - missing if positive else total + missing
        positive = not positive
        n = h
        a, d = d, a
        s = n * (n - 1) // 2
