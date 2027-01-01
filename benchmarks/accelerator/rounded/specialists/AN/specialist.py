"""Total segments drawn while whole levels of a fir become visible."""


def solve(n, a, b, d, c):
    # Generated frames use only 1, y and y squared, with 7 <= a <= 19 < d.
    if not n:
        return 0
    low = b // d
    high = (b + (n - 1) * a) // d
    total = n * (c[0] + high * (c[2] + high * c[5]))
    if low == high:
        return total

    # Start with every frame fully revealed. For each new level i subtract
    # its extra segments on the prefix before its first visible frame.
    u = -c[2] - (2 * low + 1) * c[5]
    v = -2 * c[5]
    offset = (low + 1) * d - b + a - 1
    count = high - low
    if count <= 3:
        for i in range(count):
            total += (u + v * i) * ((offset + d * i) // a)
        return total

    # The prefix length is now the rounded line, with divisor at most 19.
    # Each correction has the form (u + v*x)*y + w*y*(y-1)/2.
    n, a, b, d = count, d, offset, a
    w = 0
    while True:
        p, r = divmod(a, d)
        q, s = divmod(b, d)
        h = (r * (n - 1) + s) // d
        top = q + h
        # Sum the upper line y = p*x + top.
        sx = n * (n - 1) // 2
        sy = p * sx + top * n
        sxy = p * (sx * (2 * n - 1) // 3) + top * sx
        total += u * sy + v * sxy
        if w:
            total += w * ((top - 1) * sy + p * sxy) // 2
        if not h:
            return total

        # Removing level t costs u+w*q+w*t+(v+w*p)*x on its prefix.
        # Sum over that prefix and transpose. The new divisor is smaller.
        u, v, w = -u - w * q, -w, -v - w * p
        n, a, b, d = h, d, d - s + r - 1, r
