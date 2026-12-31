"""Nested totals with nonzero base allowances in dependent ranges."""

from math import comb


def _pairs(n):
    # With one loop left, summing its index counts pairs, C(width, 2).
    # Choosing x raises every later base width from width to width + 8*x.
    differences = [0, 0, 1]
    for depth in range(2, 6):
        samples = []
        for width in range(depth + 2):
            samples.append(sum(
                coefficient * comb(width + 8 * x, k)
                for x in range(width)
                for k, coefficient in enumerate(differences)
            ))
        differences = []
        while samples:
            differences.append(samples[0])
            samples = [right - left for left, right in zip(samples, samples[1:])]
    return sum(coefficient * comb(n, k) for k, coefficient in enumerate(differences))


def cases():
    n = 10**15
    linear = n * (n - 1) // 2
    square = linear * (2 * n - 1) // 3
    seats = 77 * n + 144 * linear + 64 * square
    rebate = sum(-9 * (b + 1) * (n * (n + 2 * b + 8 * c) + 8 * linear)
                 for b in range(17) for c in range(30))
    kits = 0
    for i in range(3):
        for j in range(3 + 2 * i):
            for k in range(1 + j):
                for r in range(2 + i + k):
                    for s in range(1 + 2 * j + 3 * r):
                        kits += (s - r) * (k - 4) * (i - j) + 11
    rounds = sum((t + 1)**2 - 23
                 for r in range(9) for s in range(4 + r) for t in range(s))
    return (
        (
            "seat-cost",
            "sum(2*j+base for i in range(1000000000000000) for j in range(7+8*i))",
            {"base": 5},
            seats,
        ),
        (
            "queue-plans",
            "sum((m+1)*(m+2)*(m+3)*(m+4)*(m+5) for i in range(1000000000000000) "
            "for j in range(1+i) for k in range(1+j) for r in range(1+k) for m in range(1+r))",
            {},
            120 * comb(n + 9, 10),
        ),
        (
            "carrier-rebate",
            "sum(-9*(b+1) for a in range(1000000000000000) for b in range(17) "
            "for c in range(30) for d in range(1000000000000000+3*a+5*a+2*b+8*c))",
            {},
            rebate,
        ),
        (
            "kit-work",
            "sum((s-r)*(k+adjustment)*(i-j)+11 for i in range(3) for j in range(2*i+3) "
            "for k in range(1+j) for r in range(2+i+k) for s in range(1+2*j+3*r))",
            {"adjustment": -4},
            kits,
        ),
        (
            "empty-station",
            "sum(price-k for i in range(4) for j in range(8*i+11) for k in range(0))",
            {"price": 1000000},
            0,
        ),
        (
            "rounds",
            "sum((t+1)*(t+1)-unit for r in range(9) for s in range(4+r) for t in range(s))",
            {"unit": 23},
            rounds,
        ),
        (
            "balance",
            "sum((2*j-6*i-3)*(2*j-6*i-3)*(2*j-6*i-3)+credit "
            "for i in range(1000000000000000) for j in range(4+6*i))",
            {"credit": -17},
            -17 * n * (3 * n + 1),
        ),
        (
            "bundle-pairs",
            "sum(e for a in range(1000000000000000) for b in range(1000000000000000+8*a) "
            "for c in range(1000000000000000+8*a+8*b) "
            "for d in range(1000000000000000+8*a+8*b+8*c) "
            "for e in range(1000000000000000+8*a+8*b+8*c+8*d))",
            {},
            _pairs(n),
        ),
    )
