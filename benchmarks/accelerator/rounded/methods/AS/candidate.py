"""Sum a cubic in the index and a rounded affine quantity using integers."""


def _count(n, a, b, d):
    # Bare floor sum. Read the horizontal strips in reverse order so the
    # lengths themselves form another floor sequence with denominator a.
    count = 0
    while True:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        count += n * (m * (n - 1) + 2 * v) // 2
        top = a * n + b
        if top < d:
            return count
        n, b = divmod(top, d)
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n <= 2:
        y = b // d
        first = c0 + y * (c2 + y * (c5 + y * c9))
        if n == 1:
            return first
        y = (a + b) // d
        return first + c0 + c1 + c3 + c6 + y * (c2 + c4 + c7 + y * (c5 + c8 + y*c9))

    tri = n * (n - 1) // 2
    base = n*c0 + tri*(c1 + tri*c6)
    cubic = c7 or c8 or c9
    if not (cubic or c4 or c5):
        if c3:
            base += c3 * (tri * (2*n - 1) // 3)
        return base + c2 * _count(n, a, b, d) if c2 else base
    sq = tri * (2*n - 1) // 3
    base += sq*c3
    if not a:
        y = b // d
        return base + y*(n*(c2 + y*(c5 + c9*y)) + tri*(c4 + c8*y) + sq*c7)

    # Scaled mixed polynomial y * (p + q*x + r*x*x + s*y + t*x*y + u*y*y).
    # The same six slots suffice after every transposition. The purely
    # quadratic path stores half the coefficient of x*y in q.
    if cubic:
        p, q, r, s, t, u = 6*c2, 6*c4, 6*c7, 6*c5, 6*c8, 6*c9
    else:
        p, q, s = 2*c2, c4, 2*c5
    acc = 0
    while True:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        # y = m*x + v +/- z. Reflecting the fractional part when needed
        # keeps the next denominator at most half the present one.
        reverse = a + a > d
        if reverse:
            m, a, b = m + 1, d - a, d - 1 - b
        h = (a * (n - 1) + b) // d
        k = v - h if reverse else v + h

        # First charge every index as though z were at its maximum h.
        # The moments below sum (m*x+k) times 1, x and optionally x^2.
        w0, w1 = m*tri + k*n, m*sq + k*tri
        if cubic:
            acc += (p + k*(s + k*u))*w0 + (q + k*t + m*(s + 2*k*u))*w1
            acc += (r + m*(t + m*u)) * (m*tri*tri + k*sq)
        else:
            acc += (p + k*s)*w0 + (2*q + m*s)*w1
        if not h:
            break

        # Substitute m*x+v +/- z, retaining only terms containing z.
        # For each strip j subtract the increment from j to j+1 over the
        # first L indices, L = (d*j + d-b+a-1)//a.
        if cubic:
            three_u = 3*u
            sv, tm = s + three_u*v, t + three_u*m
            p += v*(s + sv)
            q += 2*(m*sv + v*t)
            r += m*(t + tm)
            if reverse:
                p, q, r, u, three_u = -p, -q, -r, -u, -three_u
            # Summing 1, x, x^2 below L creates powers L, L^2, L^3.
            # r,t stay divisible by three and r-q-t stays even.
            third = r // 3
            s = (r - q - tm) // 2
            p, q, r = third - p - sv - u - s, tm - 2*sv - three_u, -three_u
            t, u = -tm, -third
        else:
            p += 2*v*s
            q += m*s
            if reverse:
                p, q = -p, -q
            p, q, s = q - p - s, -s, -q

        n, a, b, d = h, d, d - b + a - 1, a
        if n == 1:
            y = b // d
            acc += y * (p + y*(s + y*u)) if cubic else y * (p + y*s)
            break
        tri = n * (n - 1) // 2
        sq = tri * (2*n - 1) // 3
    return base + acc // (6 if cubic else 2)
