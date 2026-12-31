"""Eight exact range totals for fourth powers of offsets."""

from math import comb


def _fourth(m):
    return m * (m + 1) * (2 * m + 1) * (3 * m * (m + 1) - 1) // 30


def _fifth(m):
    return m**2 * (m + 1)**2 * (2 * m * (m + 1) - 1) // 12


def cases():
    n = 10**15
    center = 1000000
    alignment = _fourth(center) + _fourth(n - 1 - center)
    lag = -14 * (n * _fourth(n - 1) - _fifth(n - 1))

    # With n-1 available slots and span d there are C(d-1,3) interior
    # choices. Summing the possible first-slot weights gives C(n-d,2).
    checkpoints = sum(c * comb(n, k) for k, c in
                      enumerate((256, 1476, 3020, 2640, 840), start=6))

    panel = 0
    for i in range(3):
        for j in range(1 + i):
            for k in range(1 + 2 * i + j):
                for r in range(2):
                    for m in range(1 + 2 * k + 8 * r + j):
                        error = m + k - (i + j + r + 5)
                        panel += (r + 1) * error**4

    bias = sum((i - j + center)**4 - (i - j - center)**4
               for i in range(7) for j in range(i + 5))
    batch = sum((i * j - 317)**4 for i in range(11) for j in range(8 * i + 1))
    dispatch = 17 * n**2 * (1 + 8 * (n - 1))

    return (
        (
            "alignment",
            "sum((i-center)*(i-center)*(i-center)*(i-center) for i in range(1000000000000000))",
            {"center": center},
            alignment,
        ),
        (
            "queue-lag",
            "sum(-7*(j-i)*(j-i)*(j-i)*(j-i) for i in range(1000000000000000) "
            "for j in range(1+2*i))",
            {},
            lag,
        ),
        (
            "checkpoints",
            "sum((s+1)*(i-s)*(i-s)*(i-s)*(i-s) for i in range(999999999999999) "
            "for j in range(i) for k in range(j) for r in range(k) for s in range(r))",
            {},
            checkpoints,
        ),
        (
            "panel-fit",
            "sum((r+1)*(m-i-j+k-r+offset)*(m-i-j+k-r+offset)"
            "*(m-i-j+k-r+offset)*(m-i-j+k-r+offset) "
            "for i in range(3) for j in range(1+i) for k in range(1+2*i+j) "
            "for r in range(2) for m in range(1+2*k+8*r+j))",
            {"offset": -5},
            panel,
        ),
        (
            "empty-tray",
            "sum(-1000000*(h-9)*(h-9)*(h-9)*(h-9) for i in range(1) "
            "for j in range(1000000000000000) for k in range(8*i) "
            "for h in range(1+8*j+8*k))",
            {},
            0,
        ),
        (
            "bias-gap",
            "sum((i-j+c)*(i-j+c)*(i-j+c)*(i-j+c)-(i-j-c)*(i-j-c)*(i-j-c)*(i-j-c) "
            "for i in range(7) for j in range(5+i))",
            {"c": center},
            bias,
        ),
        (
            "batch-size",
            "sum((i*j-target)*(i*j-target)*(i*j-target)*(i*j-target) "
            "for i in range(11) for j in range(1+8*i))",
            {"target": 317},
            batch,
        ),
        (
            "dispatch",
            "sum((x-y)*(x+y-2*z)*(x+y-2*z)*(x+y-2*z)*(x+y-2*z)+fee "
            "for x in range(1000000000000000) for y in range(1000000000000000) "
            "for z in range(1+8*x+8*y))",
            {"fee": 17},
            dispatch,
        ),
    )
