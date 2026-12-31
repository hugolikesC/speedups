"""Eight maximum-degree totals for bounded loop sums."""

from math import comb, prod


def cases():
    n = 10**15
    # A nine-position test vector has i independent choices per position.
    vectors = (2*n**10 - 10*n**9 + 15*n**8 - 14*n**6 + 10*n**4 - 3*n**2) // 20

    # Choose ten events. The last two are the ordered reviews. The first
    # eight can fill the work slots in any of 8! orders.
    rebate = -999983
    reviews = rebate * 40320 * comb(n, 10)

    # k runs symmetrically around i+j. Only the flat charge survives.
    runs = n - 7
    fee = 19
    balance = fee * runs * (8*runs*runs - 3*runs - 2) // 3

    # Small direct controls keep the formulas independent of their spelling.
    loss = 0
    for i in range(4):
        for j in range(i + 1):
            for k in range(j + 1):
                for h in range(8*j + 2*k):
                    loss -= 1000000 * (i + j - k + h - 1)**6

    delta = 999983
    price = 37
    jobs = 0
    for i in range(3):
        for j in range(i + 1):
            for k in range(1 + i + j):
                for h in range(2*j + 1):
                    for m in range(1 + 2*i + 3*j + k + h):
                        jobs += price * (i + j - k + h + m + delta)**5 - 17

    # Five independent catalogues have successive starting weights 1..5.
    extents = (n, n-1, n-2, n-3, n-4)
    bundles = prod(length * (length - 1 + 2*start) // 2
                   for start, length in enumerate(extents, 1))

    pitch, target = 999999, 1000000
    rack = sum((pitch*i + j - target)**8 for i in range(6) for j in range(8*i + 3))

    return (
        (
            "test-vectors",
            "sum(i*i*i*i*i*i*i*i*i for i in range(n))",
            {"n": n},
            vectors,
        ),
        (
            "review-rebate",
            "sum(rebate*j*(j-1)*(j-2)*(j-3)*(j-4)*(j-5)*(j-6)*(j-7) "
            "for i in range(n) for j in range(i))",
            {"n": n, "rebate": rebate},
            reviews,
        ),
        (
            "balance",
            "sum((k-i-j)*(k-i-j)*(k-i-j)*(k-i-j)*(k-i-j)*(k-i-j)*(k-i-j)+fee "
            "for i in range(n) for j in range(2*i+1) for k in range(2*i+2*j+1))",
            {"n": runs, "fee": fee},
            balance,
        ),
        (
            "queue-loss",
            "sum(-1000000*(i+j-k+h-1)*(i+j-k+h-1)*(i+j-k+h-1)"
            "*(i+j-k+h-1)*(i+j-k+h-1)*(i+j-k+h-1) "
            "for i in range(4) for j in range(i+1) for k in range(j+1) "
            "for h in range(8*j+2*k))",
            {},
            loss,
        ),
        (
            "no-vendors",
            "sum(i*j*k*h*m for i in range(n) for j in range(8*i+1) "
            "for k in range(0) for h in range(i+j+k) for m in range(8*i+8*j+8*k+8*h+1))",
            {"n": n},
            0,
        ),
        (
            "job-score",
            "sum(price*(i+j-k+h+m+delta)*(i+j-k+h+m+delta)*(i+j-k+h+m+delta)"
            "*(i+j-k+h+m+delta)*(i+j-k+h+m+delta)-17 "
            "for i in range(3) for j in range(i+1) for k in range(1+i+j) "
            "for h in range(2*j+1) for m in range(1+2*i+3*j+k+h))",
            {"delta": delta, "price": price},
            jobs,
        ),
        (
            "configurations",
            "sum((i+1)*(j+2)*(k+3)*(h+4)*(m+5) for i in range(a) for j in range(b) "
            "for k in range(c) for h in range(d) for m in range(e))",
            dict(zip("abcde", extents)),
            bundles,
        ),
        (
            "rack-stress",
            "sum((pitch*i+j-target)*(pitch*i+j-target)*(pitch*i+j-target)*(pitch*i+j-target)"
            "*(pitch*i+j-target)*(pitch*i+j-target)*(pitch*i+j-target)*(pitch*i+j-target) "
            "for i in range(6) for j in range(8*i+3))",
            {"pitch": pitch, "target": target},
            rack,
        ),
    )
