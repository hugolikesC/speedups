"""Fixed exact range totals for large compensating charges."""

from math import comb


def _buffer_total():
    # The centred position charge sums to zero in each nonempty line.
    # Only the linear correction remains, including at a zero width.
    total = 0
    for a in range(3):
        for b in range(a + 2):
            for c in range(2*a + b):
                for d in range(c + 1):
                    width = 3*d + c
                    total += width * (-3*(a-b) + c) - width*(width-1)//2
    return total


def _promotion_total():
    # Count offers with the same outer profile by an arithmetic progression.
    total = 0
    for a in range(3):
        for b in range(a+1):
            for c in range(b+2):
                count = 8*a + b + c + 1
                initial = 13 - (a+1)*(17*c + 29*(b+1))
                total += count*initial + 17*(a+1)*count*(count-1)//2
    return total


def cases():
    n = 10**15
    return (
        (
            "meter-credit",
            "sum(rate * (3*i*i + 3*i + 1 - batch*batch*batch*batch*batch) - 1"
            " for i in range(1000000000000000))",
            {"rate": 999983, "batch": 1000000},
            -n,
        ),
        (
            "transfer-rebate",
            "sum(rate * (p-q) * p*q * p*q * p*q * (p+q+1) + rebate"
            " for p in range(1000000000000000) for q in range(1000000000000000))",
            {"rate": 1067, "rebate": -9},
            -9*n*n,
        ),
        (
            "checkpoint-balance",
            "sum(scale * (a-b-d+e) * (a-e) * (a-e) * (a-e) * (a-e) + fee"
            " for a in range(1000000000000000) for b in range(a+1)"
            " for c in range(b+1) for d in range(c+1) for e in range(d+1))",
            {"scale": -1000000, "fee": 3},
            3*comb(n+4, 5),
        ),
        (
            "buffer-slots",
            "sum(block*block*block*block * (2*e + 1 - 3*d - c) + adjust*(a-b) + c - e"
            " for a in range(3) for b in range(a+2) for c in range(2*a+b)"
            " for d in range(c+1) for e in range(3*d+c))",
            {"block": 850000, "adjust": -3},
            _buffer_total(),
        ),
        (
            "warehouse-gaps",
            "sum(pack*pack*pack*pack * (i-2*j+k) + rate*(i-j)"
            " for i in range(1000003) for j in range(i) for k in range(j))",
            {"pack": 750000, "rate": 7},
            7*comb(1000004, 4),
        ),
        (
            "rounding-unit",
            "sum(unit*unit*unit*unit*unit*unit*unit*(j-4*i) + 22*i - 35"
            " for i in range(3) for j in range(8*i+1))",
            {"unit": 1000000},
            1,
        ),
        (
            "empty-channel",
            "sum((-999983 * a + b) * (d-c) + credit"
            " for a in range(1000000000000000) for b in range(4*a+2)"
            " for c in range(0) for d in range(8*a+7*b+c+2))",
            {"credit": -12},
            0,
        ),
        (
            "promotion",
            "sum((award * (d-c) - cost*(b+1)) * (a+1) + 13"
            " for a in range(3) for b in range(a+1)"
            " for c in range(b+2) for d in range(3*a + 5*a + b + c + 1))",
            {"award": 17, "cost": 29},
            _promotion_total(),
        ),
    )
