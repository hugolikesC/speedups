"""Neighbor differences in nested grids and ordered ranges."""

from math import comb


def cases():
    limit = 10**15
    aisle = sum(
        -11 * ((8*a + 2*b + c)**2 - d*d)
        for a in range(4)
        for b in range(2*a)
        for c in range(1+b)
        for d in range(a+c)
    )
    credits = sum(-6*c for a in range(5) for b in range(a+2) for c in range(a+b))
    motion = 0
    for a in range(4):
        for b in range(a + 1):
            stop = 3*a + 2*b
            motion += 3 * stop * (stop - 1)

    return (
        (
            "square-rings",
            "sum((i*i+j+1)*(i*i+j+1)-(i*i+j)*(i*i+j)"
            " for i in range(1000000000000000) for j in range(1+i+i))",
            {},
            limit**4,
        ),
        (
            "drift-grid",
            "sum(2*(x-y)*(x-y)*(x-y)-(x+1-y)*(x+1-y)*(x+1-y)"
            "-(x-y-1)*(x-y-1)*(x-y-1)"
            " for x in range(1000000000000000) for y in range(999999999999999))",
            {},
            -3 * limit * (limit - 1),
        ),
        (
            "release-matrix",
            "sum((e+1)*e*(e-1)*(e-2)*(e-3)-e*(e-1)*(e-2)*(e-3)*(e-4)"
            " for a in range(999999999999998) for b in range(0+a)"
            " for c in range(b+0) for d in range(0+c) for e in range(d+0))",
            {},
            120 * comb(limit - 2, 9),
        ),
        (
            "aisle-rebate",
            "sum(rate*((v+1-d)*(v+1-d)-(v-d)*(v-d)) for a in range(4)"
            " for b in range(2*a+0) for c in range(1+b) for d in range(a+c+0)"
            " for v in range(2*b+0+d+8*a+c))",
            {"rate": -11},
            aisle,
        ),
        (
            "closed-store",
            "sum((a+b+c+1)*(a+b+c+1)-(a+b+c)*(a+b+c)"
            " for a in range(7) for b in range(1+a) for c in range(0))",
            {},
            0,
        ),
        (
            "scan-credit",
            "sum(-3+(d+1)*(d+1)-2*c*(d+1)-d*d+2*c*d"
            " for a in range(5) for b in range(2+a) for c in range(0+a+b)"
            " for d in range(0+c+c))",
            {},
            credits,
        ),
        (
            "stencil",
            "sum(x*x*x*x*x*x*x*x*x-(x-1)*(x-1)*(x-1)*(x-1)*(x-1)"
            "*(x-1)*(x-1)*(x-1)*(x-1) for x in range(23))",
            {},
            22**9 + 1,
        ),
        (
            "motion",
            "sum((d+1)*(d+1)*(d+1)-2*d*d*d+(d-1)*(d-1)*(d-1)"
            " for a in range(4) for b in range(1+a) for d in range(0+3*a+2*b))",
            {},
            motion,
        ),
    )
