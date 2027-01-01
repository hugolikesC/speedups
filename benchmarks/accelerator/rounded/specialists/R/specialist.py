"""Exact cost of the six film panels on each padded print."""


def solve(n, a, b, d, c):
    # The three sides have fixed integer offsets from y. The resulting
    # price is fixed + linear*y + square*y*y, with 0 < a < d.
    if not n:
        return 0
    fixed, linear, square = c[0], c[2], c[5]
    first, rem = divmod(b, d)
    rises = (a * (n - 1) + rem) // d
    last = first + rises
    total = n * (fixed + last * (linear + square * last))
    if not rises:
        return total

    # Charge the final size everywhere, then refund each increase on
    # the prefix before it first applies. Increase j starts at batch
    # (d*j + d-rem+a-1)//a and costs linear + (2*first+2*j+1)*square.
    p, q, r = -linear - (2 * first + 1) * square, -square, 0
    n, a, b, d = rises, d, d - rem + a - 1, a

    # Remaining correction is y*(p + 2*q*x + r*y). Each exchange of
    # axes at least halves the denominator, initially at most 1020.
    while n > 2:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2 * a > d:
            # Replace y by -y using -floor(t/d) = floor((d-1-t)/d).
            m, v, a, b = -m - 1, -v, d - a, d - 1 - b
            p, q = -p, -q
        height = (a * (n - 1) + b) // d
        h = v + height
        slope = q + m * r
        tri = n * (n - 1) // 2
        # Substitute y=m*x+h and sum the resulting quadratic.
        total += n * h * (p + h * r) + tri * (m * p + 2 * h * slope)
        total += tri * (2 * n - 1) // 3 * m * (q + slope)
        if not height:
            return total
        # Each missing increment is affine in x. Its prefix sum is
        # quadratic in the prefix length, giving the same form again.
        p, q, r = slope - p - (2 * v + 1) * r, -r, -slope
        n, a, b, d = height, d, d - b + a - 1, a

    y = b // d
    total += y * (p + r * y)
    if n == 2:
        y = (a + b) // d
        total += y * (p + 2 * q + r * y)
    return total
