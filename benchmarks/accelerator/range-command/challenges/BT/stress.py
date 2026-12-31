"""Fixed totals sensitive to grouping, signs and repeated indices."""

from math import comb


def cases():
    n = 10**15
    batches = n - 4
    extent = n - 31
    triangle = extent * (extent - 1) // 2

    # Group the signed handoff cost as (a-b-1)*e + (b-a-c)*d.
    handoffs = 0
    for a in range(3):
        for b in range(2*a+1):
            for d in range(a+b+1):
                for c in (0, 1):
                    length = d + 3*c
                    handoffs += (a-b-1) * (length*(length-1)//2) + (b-a-c)*d*length

    # Visit the refund bands first. The two mixed x*y terms cancel.
    refunds = sum(
        x + y*(3-y) + z*(x+1-y)
        for y in range(8)
        for x in range(max(0, y-1), 7)
        for z in range(1+x+2*y)
    )
    return (
        (
            "storage-growth",
            "sum((i+1)*(i+1)*(i+1)-i*i*i-rate*i+rate for i in range(days))",
            {"days": n, "rate": 17},
            n**3 - 17*comb(n, 2) + 17*n,
        ),
        (
            "rebate-pairs",
            "sum((i-j)*(i+j)-i*i+j*credit-(credit*j+j)"
            " for i in range(1000000000000000) for j in range(i+1))",
            {"credit": 999983},
            -2 * comb(n+2, 4),
        ),
        (
            "batch-endpoints",
            "sum((j+i+1)*(j+i+1)-(j+i)*(i+j)-i+i*correction"
            " for i in range(batches) for j in range(2*i+i+1))",
            {"batches": batches, "correction": -3},
            (batches-1)*batches*(2*batches-1)//2 + 4*comb(batches, 2) + batches,
        ),
        (
            "print-sets",
            "sum((a*a-a+2)*(b+b-1)*(c- -1)-(d-e)*(d-e)*fee+e*fee-d*fee"
            " for a in range(stacks) for b in range(3) for c in range(4)"
            " for d in range(2) for e in range(5))",
            {"stacks": n, "fee": 9},
            300*(2*comb(n, 3)+2*n) - 360*9*n,
        ),
        (
            "shift-handoffs",
            "sum(a-b-c*d+(a-b)*(e-d)-(e-(b-a)) for a in range(3)"
            " for b in range(2*a+1) for c in range(2) for d in range(a+b+1)"
            " for e in range(2*c+d+c))",
            {},
            handoffs,
        ),
        (
            "late-refunds",
            "sum(x--3*y+z*(x-y+1)-x*y+(x-y)*y for x in range(7)"
            " for y in range(x+2) for z in range(x+2*y+1))",
            {},
            refunds,
        ),
        (
            "empty-lots",
            "sum((a+b)*(c+a-b)-b*a+(a-c)*(b+c) for a in range(lots)"
            " for b in range(1) for c in range(5*b+3*b))",
            {"lots": n-1},
            0,
        ),
        (
            "sensor-moment",
            "sum(p*p*p*(p*p-1)*(p*p-1)*(p-1)*(p+1) for p in range(extent))",
            {"extent": extent},
            2 * triangle**2 * (triangle-1)**2 * (8*triangle-9) // 5,
        ),
    )
