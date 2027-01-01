"""Total band length for independent print runs of increasing size.

All stack sides together measure twice the thickness times the total
signature count. Each run also needs one fixed wrap per started bundle.
For positive size m, that bundle count is 1 + (signatures - 1) // m.

After taking out the common bundles, sum (a*x + b) // m for n runs,
with 0 <= b < m. Write a*n + b = h*m + r. Level j, for 1 <= j <= h,
is reached in (a*n + b - j*m) // a runs. Counting levels backwards
therefore gives (m*k + r) // a for k from 0 to h-1. Sum its whole
linear part and repeat with slope m % a and divisor a. This takes
logarithmic work in the positive gain and constant extra space.
"""


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    first = params["first"]
    a = params["gain"]
    m = params["size"]
    sides = n * params["thick"] * (2 * first + (n - 1) * a)

    common, b = divmod(first - 1, m)
    bundles = n * (common + 1)
    while a:
        top = a * n + b
        if top < m + a:  # Even the last run stays below the next level.
            break
        n, r = divmod(top, m)
        if a == 1:  # The reversed levels are already integral.
            bundles += n * (m * (n - 1) + 2 * r) // 2
            break
        slope, rem = divmod(m, a)
        base, b = divmod(r, a)
        bundles += n * (slope * (n - 1) + 2 * base) // 2
        m, a = a, rem
    return sides + params["wrap"] * bundles
