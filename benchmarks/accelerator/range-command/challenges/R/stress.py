"""Repeated coordinates, zero offsets and exact nested totals."""

from math import comb


def cases():
    n = 10**15
    packing = sum(
        gap * gap * (a + b - c) - 8 * b
        for a in range(1, 4)
        for b in range(2 * a)
        for c in range(a + b)
        for d in range(2 * c)
        for gap in range(-d, a + b + 2 * c)
    )
    preview = sum(
        dx * dx + dy * dy
        for w in range(7)
        for h in range(5)
        for dx in range(-w, w)
        for dy in range(-2 * h, 2 * h)
    )
    ledger = 0
    for i in range(11):
        for j in range(2 * i):
            count = 2 * i + 3 * j
            ledger += count * (19 * (i - j) - 7 * (count - 1))

    return (
        (
            "latency-skew",
            "sum((j-4*i)*(j-4*i)*(j-4*i) for i in range(1000000000000000)"
            " for j in range(i+3*i+0+4*i))",
            {},
            -64 * (n * (n - 1) // 2)**2,
        ),
        (
            "shortlist",
            "sum(m*(m-1)*(m-2)*(m-3)*(m-4) for i in range(1000000000000000)"
            " for j in range(0+i) for k in range(j+0) for l in range(0+k)"
            " for m in range(l+0))",
            {},
            120 * comb(n, 10),
        ),
        (
            "empty-crew",
            "sum(wage*(a+b)*(a+b) for a in range(8) for b in range(a+a+0)"
            " for c in range(0))",
            {"wage": 43},
            0,
        ),
        (
            "packing",
            "sum((e-d)*(e-d)*(a+b-c)+adjust*(b+b) for a in range(4)"
            " for b in range(a+0+a) for c in range(a+0+b)"
            " for d in range(c+0+c) for e in range(d+a+c+b+0+c))",
            {"adjust": -4},
            packing,
        ),
        (
            "preview-grid",
            "sum((x-w)*(x-w)+(y-h-h)*(y-h-h) for w in range(7)"
            " for h in range(5) for x in range(w+0+w) for y in range(0+2*h+h+h))",
            {},
            preview,
        ),
        (
            "ledger",
            "sum(-7*(k+k)+rate*(i-j) for i in range(11) for j in range(i+i+0)"
            " for k in range(2*j+0+i+i+j))",
            {"rate": 19},
            ledger,
        ),
        (
            "calibration",
            "sum((x-mid)*(x-mid)*(x-mid)*(x-mid)*(x-mid)*(x-mid)*(x-mid)"
            "*(x-mid)*(x-mid)+bias for x in range(41))",
            {"mid": 20, "bias": -11},
            -11 * 41,
        ),
        (
            "log-replay",
            "sum((i+i+1)*(k+1) for i in range(2)"
            " for j in range(999999999999992+i+7*i) for k in range(j+0))",
            {},
            comb(n - 7, 3) + 3 * comb(n + 1, 3),
        ),
    )
