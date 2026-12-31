"""Exact total packing volume for the three nested tray ranges."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 3:
        return 0

    _, footprint, height = expr
    _, length, width = footprint
    pitch = length[2][1]
    area = length[1] * width[1]
    linear = pitch * (length[1] + width[1])
    square = pitch * pitch

    # At outer index k the mean of the two smaller indices' sum is k-1.
    # Thus mean height is intercept + slope*k across the k*(k-1)/2 pairs.
    rise = height[2][1]
    intercept = height[1] - rise
    slope = 2 * rise

    # Mean volume P(k) = a + b*k + c*k^2 + d*k^3.
    a = area * intercept
    b = linear * intercept + area * slope
    c = square * intercept + linear * slope
    d = square * slope

    # Choose Q with (k+1)Q(k+1) - (k-2)Q(k) = 60P(k).
    # Multiplication by k(k-1)/120 makes the sum telescope.
    q = 10 * d * n + 12 * (c - d)
    q = q * n + (15 * b - 9 * c - d)
    q = q * n + (20 * a - 5 * b - c + d)
    return n * (n - 1) * (n - 2) * q // 120
