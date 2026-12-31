"""Quintic price totals for fixed, dependent and empty order ranges."""

from math import comb


def _rush():
    total = 0
    for i in range(4):
        for j in range(2*i + 1):
            for k in range(8*i + 7*j + 1):
                total += (i + 1) * (j + 1) * (12 + k) * (k - j)**2
    return total


def _packing():
    total = 0
    for i in range(3):
        for j in range(i + 1):
            for k in range(j + 2):
                for r in range(i + k):
                    for s in range(1 + j + 2*r):
                        total += (s - 3) * (s + 1) * (i + j + 1) * (k + 1) * (r + 1)
    return total


def _sixths(n):
    return n * (n + 1) * (2*n + 1) * (3*n**4 + 6*n**3 - 3*n + 1) // 42


def cases():
    n = 10**15
    t = n * (n + 1) // 2
    m = n - 1
    return (
        (
            "peak-tariff",
            "sum(rate*(i+1)*(i+1)*(i+1)*(i+1)*(i+1) - credit for i in range(n))",
            {"rate": 37, "credit": 900, "n": n},
            37 * (t*t * (4*t - 1) // 3) - 900*n,
        ),
        (
            "bundle-orders",
            "sum(fee*s*(s-1)*(s-2)*(s-3)*(s-4) for i in range(n) "
            "for j in range(i) for k in range(j) for r in range(k) for s in range(r))",
            {"fee": 9, "n": n},
            9 * 120 * comb(n, 10),
        ),
        (
            "option-cost",
            "sum(rate*(i+1)*(j+1)*(k-allowance)*(r+1)*(s+1) "
            "for i in range(7) for j in range(3) for k in range(999998) "
            "for r in range(5) for s in range(11))",
            {"rate": 1000000, "allowance": 499999},
            -1000000 * 28 * 6 * 499999 * 15 * 66,
        ),
        (
            "idle-press",
            "sum((setup+i+j+k+r)*(i+1)*(j+1)*(k+1)*(r+1) "
            "for i in range(6) for j in range(1) for k in range(8*j) "
            "for r in range(i+k+1))",
            {"setup": 17},
            0,
        ),
        (
            "rush-fee",
            "sum((rush+k)*(k-j)*(k-j)*(i+1)*(j+1) "
            "for i in range(4) for j in range(2*i+1) for k in range(8*i+7*j+1))",
            {"rush": 12},
            _rush(),
        ),
        (
            "marginal",
            "sum(unit*(((((6*j+15)*j+20)*j+15)*j+6)*j+1) "
            "for i in range(n) for j in range(2*i+1))",
            {"unit": 7, "n": m},
            7 * (_sixths(2*m) - 64 * _sixths(m)),
        ),
        (
            "transfer",
            "sum(-1000000 + rate*(i-j)*(i-j)*(i-j)*(i-j)*(i-j) "
            "for i in range(side) for j in range(side))",
            {"rate": 997, "side": n},
            -1000000 * n*n,
        ),
        (
            "packing",
            "sum((s-rebate)*(s+1)*(i+j+1)*(k+1)*(r+1) "
            "for i in range(3) for j in range(i+1) for k in range(j+2) "
            "for r in range(i+k) for s in range(1+j+2*r))",
            {"rebate": 3},
            _packing(),
        ),
    )
