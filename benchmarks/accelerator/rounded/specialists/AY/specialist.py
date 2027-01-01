"""Receiving and inspection milliseconds for a packet delivery range."""


def solve(n, a, b, d, c):
    # Only setup, scan, tray and distance terms occur. The generated
    # section count increases by at most one per packet, with 7 <= a <= 19.
    if not n:
        return 0
    tray, width = c[2], c[5]
    first, offset = divmod(b, d)
    changes = (a * (n - 1) + offset) // d
    last = first + changes
    total = n * (c[0] + last * (tray + width * last)) + c[1] * (n * (n - 1) // 2)
    if not changes:
        return total

    # All deliveries were charged for the last section count. Refund the
    # ith increase on the prefix before that section opens, starting at i=0.
    # The prefix has length floor((d*i + d - offset + a - 1)/a).
    p = tray + width * (2 * first + 1)
    n, a, b, d = changes, d, d - offset + a - 1, a
    if n <= 2:
        total -= p * (b // d)
        if n == 2:
            total -= (p + 2 * width) * ((a + b) // d)
        return total

    # Subtract y*(p + 2*q*i + r*(y-1)) summed over i, with y the prefix
    # length. After inversion the denominator is at most 19 and decreases.
    q, r = width, 0
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        w = v + h
        # First replace y by the upper line u*i+w, using sums of i and i².
        sx = n * (n - 1) // 2
        sy = u * sx + n * w
        sxy = u * (sx * (2 * n - 1) // 3) + w * sx
        total -= (p + r * (w - 1)) * sy + (2 * q + r * u) * sxy
        if not h:
            return total

        # A missing level t contributes p+2*q*i+2*r*(u*i+v+t).
        # Sum that over the new prefix and negate to undo the overcharge.
        p, q, r = -p - 2 * r * v, -r, -q - r * u
        n, a, b, d = h, d, d - b + a - 1, a
