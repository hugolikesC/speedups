"""Exact squared error for a descending whole-microvolt reference."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    # The reference and signal share the whole step. The initial signal
    # is integral and 0 < drift <= 225 < d, leaving offset-ceil(drift*x/d).
    offset = b // d + c[2] // 2
    drift = (-a) % d
    last = n - 1
    if last * drift <= d:
        return offset*offset + last*(offset-1)*(offset-1)

    # Charge all positive indices at their final drop count. Exactly
    # floor(d*j/drift) of them have dropped by at most j, for j < drops.
    # Each such prefix needs the difference between two successive squares.
    drops = (last * drift + d - 1) // d
    total = offset*offset + last*(offset-drops)*(offset-drops)
    if drops <= 6:
        for j in range(1, drops):
            total += (2*offset-2*j-1) * (d*j//drift)
        return total

    # Sum the whole spacing times j*(2*offset-2*j-1) in one polynomial.
    spacing, r = divmod(d, drift)
    total += spacing*drops*(drops-1)*(6*offset-4*drops-1) // 6
    h = r*(drops-1) // drift
    if not h:
        return total

    # Each residual level starts at L=ceil(drift*(x+1)/r). Its prefix
    # weighs L*(2*offset-L), which must be removed from the full level.
    total += h*drops*(2*offset-drops)
    n, a, b, d = h, drift, drift+r-1, r
    p, q, s = -2*offset, 0, 1
    while True:
        # Remaining sum is y*(p+2*q*x+s*y), y=floor((a*x+b)/d).
        k, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            # Substitute -y to keep the next denominator at most d/2.
            k, a, v, b = -k-1, d-a, -v, d-1-b
            p, q = -p, -q
        h = (a*(n-1) + b) // d
        g = v + h
        pairs = n*(n-1)//2
        squares = pairs*(2*n-1)//3
        total += (k*pairs + g*n)*(p + s*g) + (k*squares + g*pairs)*(2*q + k*s)
        if not h:
            return total
        # The upper line k*x+g included missing prefixes. Subtract the
        # sum of the first difference in y on each by exchanging axes.
        cross = q + k*s
        p, q, s = cross-p-(2*v+1)*s, -s, -cross
        n, a, b, d = h, d, d-b+a-1, a
