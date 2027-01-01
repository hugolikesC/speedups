"""Delivery charges for complete pallet layers of concrete edging."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    handling, step = c[2], c[4]
    # Positive slope. First bill every plot for the last plot's load.
    peak = (a * (n - 1) + b) // d
    total = n * (c[0] + peak * handling)
    total += (c[1] + peak * step) * (n * (n - 1) // 2)
    first, remainder = divmod(b, d)
    n = peak - first
    if not n:
        return total

    # Extra layer j is absent on the first floor((d*j+offset)/a) plots.
    # Subtract those handling and distance charges, doubling to avoid halves.
    offset = d - remainder + a - 1
    refund = 0
    if n <= 5:
        fixed = 2 * handling - step
        for numerator in range(offset, offset + n*d, d):
            length = numerator // a
            refund += length * (fixed + step * length)
        return total - refund // 2

    # Sum H*y + L*x*y + M*y*(y-1)/2 over the missing prefix lengths y.
    # Frontage increments and layer lengths are multiples of 25 mm, so
    # the Euclidean reductions start with effective denominator at most 38.
    a, b, d = d, offset, a
    H, L, M = handling, 0, step
    while True:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        height = (a * (n - 1) + b) // d
        k = v + height
        # Replace the rounded remainder by its maximum, giving y=m*x+k.
        tri = n * (n - 1) // 2
        ysum = m * tri + n * k
        xysum = m * (tri * (2*n - 1) // 3) + k * tri
        refund += (2*H + M*(k-1)) * ysum + (2*L + M*m) * xysum
        if not height:
            return total - refund // 2

        # Raising the remainder from j to j+1 costs H+M*v+M*j+(L+M*m)*x.
        # Subtract its sum on the prefix where that level was never reached.
        H, L, M = -H - M*v, -M, -L - M*m
        n, a, b, d = height, d, d - b + a - 1, a
