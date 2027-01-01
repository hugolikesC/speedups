"""Greenhouse receipts from an arithmetic series and a count of full flats.

Order i has b + a*i seedlings. Write a*n + b = q*m + r for flat size m.
Since 0 <= b <= m and a > 0, the number of orders reaching their kth
flat is (a*n + b - k*m) // a for 1 <= k <= q. The last count can be
zero. Reversing these thresholds gives (m*j + r) // a for 0 <= j < q.

Dividing m and r by a separates an arithmetic series from a new count
with a smaller divisor. The Euclidean reduction takes constant space
and logarithmically many steps in the original order increment. It assumes
the same unit price and per-flat rebate for every order.
"""


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    m = params["cells"]
    b = params["first"]
    if n == 1:
        return b * params["unit"] - (b // m) * params["rebate"]

    a = params["step"]
    seedlings = n * (2 * b + (n - 1) * a) // 2
    flats = 0
    while True:
        q, r = divmod(a * n + b, m)
        if q <= 1:
            flats += q * (r // a)
            break

        # Sum the integral part for all q thresholds in one step.
        slope, rest = divmod(m, a)
        base, b = divmod(r, a)
        flats += q * (2 * base + (q - 1) * slope) // 2
        if not rest:
            break
        n, m, a = q, a, rest

    return seedlings * params["unit"] - flats * params["rebate"]
