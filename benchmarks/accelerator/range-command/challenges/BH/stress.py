"""Weighted stock allocations represented by ordered cut positions."""

from math import comb


def _reviews(n):
    # x^4 in the binomial basis, indexed from order one.
    factors = (1, 14, 36, 24)
    return 3 * sum(u * v * comb(n + 1, 2 + i + j)
                   for i, u in enumerate(factors, 1)
                   for j, v in enumerate(factors, 1))


def _turnaround(n, fee):
    # Enumerate three stock bins directly. Sum the final waiting-time
    # difference as an arithmetic progression for each dispatch position.
    total = 0
    for u in range(n):
        for v in range(n - u):
            for w in range(n - u - v):
                for p in range(u + 2 * v + 2 * w + 1):
                    count = p + w
                    total += fee * (u + 1) * (v + 1) * (count * p - count * (count - 1) // 2)
    return total


def _stock(stock, waste):
    # Pick an ordered pair in each of two bins and a single in each other bin.
    total = 0
    for held in range(stock + 1):
        for first in range(stock - held + 1):
            for second in range(stock - held - first + 1):
                last = stock - held - first - second
                total += 4 * held * comb(first, 2) * second * comb(last, 2) - waste
    return total


def cases():
    n = 10**15
    ledger = 10**12 + 39
    windows = n - 1
    return (
        (
            "bundle-fees",
            "sum(fee*(a-b)*(b-c)*(c-d)*(d-e)*e for a in range(n) "
            "for b in range(a+1) for c in range(b+1) for d in range(c+1) for e in range(d+1))",
            {"n": n, "fee": 37},
            37 * comb(n + 4, 10),
        ),
        (
            "station-rebates",
            "sum(hold*(b-c-1)*(d-e-1) - rebate*(a-b-1)*(a-b-2)*(c-d-1)*e*(e-1) "
            "for a in range(n) for b in range(a) for c in range(b) "
            "for d in range(c) for e in range(d))",
            {"n": n, "hold": 83, "rebate": 1_000_000},
            83 * comb(n, 7) - 4_000_000 * comb(n, 10),
        ),
        (
            "sample-reviews",
            "sum(3*(a-b)*(a-b)*(a-b)*(a-b)*b*b*b*b for a in range(n) for b in range(a+1))",
            {"n": n - 113},
            _reviews(n - 113),
        ),
        (
            "offset-balance",
            "sum(1000000*((a-b)-(b-c))*c*(c-1)*(c-2)*(c-3)*(c-4)*(c-5) - (c+3) "
            "for a in range(n) for b in range(a+1) for c in range(b+1))",
            {"n": ledger},
            -comb(ledger + 2, 4) - 3 * comb(ledger + 2, 3),
        ),
        (
            "window-cost",
            "sum(2*t+1 for a in range(n) for b in range(a+1) for c in range(b+1) "
            "for t in range(8*a+3*b+c+2))",
            {"n": windows},
            4 * comb(windows + 2, 3) + 453 * comb(windows + 2, 4)
            + 1290 * comb(windows + 2, 5),
        ),
        (
            "no-couriers",
            "sum((a-b+1)*(t-c-4) for a in range(n) for b in range(a+1) "
            "for c in range(slots) for t in range(a+b+c))",
            {"n": n, "slots": 0},
            0,
        ),
        (
            "turnaround",
            "sum(fee*(a-b+1)*(b-c+1)*(p-q) for a in range(n) for b in range(a+1) "
            "for c in range(b+1) for p in range(a+b+1) for q in range(p+c))",
            {"n": 7, "fee": -7},
            _turnaround(7, -7),
        ),
        (
            "held-stock",
            "sum((stock-i)*(i-j)*(i-j-1)*(j-k)*k*(k-1)-waste "
            "for i in range(n) for j in range(i+1) for k in range(j+1))",
            {"n": 15, "stock": 14, "waste": 13},
            _stock(14, 13),
        ),
    )
