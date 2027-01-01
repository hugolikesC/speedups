"""Sum a carriage's squared tracking errors in square micrometres.

Center the sample times using u = 2*t - (n - 1). The doubled position
error along each axis is the doubled midpoint error plus velocity error
times u. Opposite samples cancel the cross terms, and the sum of u squared
is n*(n*n - 1)/3. Dividing once by 12 accounts for this denominator and
the doubled coordinates, even when the midpoint lies between samples.
"""


def total(n, x0, y0, vx, vy):
    if n <= 0:
        return 0
    if n == 1 or (vx == 0 and vy == 0):
        return n * (x0 * x0 + y0 * y0)

    last = n - 1
    mx = 2 * x0 + last * vx
    my = 2 * y0 + last * vy
    midpoint = mx * mx + my * my
    drift = (n * n - 1) * (vx * vx + vy * vy)
    return n * (3 * midpoint + drift) // 12
