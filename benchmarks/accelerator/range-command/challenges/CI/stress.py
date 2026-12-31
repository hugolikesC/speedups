"""Equivalent range descriptions with distinct exact summands."""

from math import comb


def _small_totals():
    adjustment = volume = 0
    for level in range(4):
        for lane in range(level + 1):
            for stack in range(2 * level + lane):
                for pallet in range(lane + stack + 1):
                    capacity = 2 * lane + 3 * stack + pallet + 1
                    for slot in range(capacity):
                        adjustment += (slot - stack) * (level - lane) - 3 * pallet
                        volume += ((level + 1) * (lane + 1) * (stack + 1)
                                   * (pallet + 1) * (slot + 1))
    return adjustment, volume


def cases():
    n = 10**15
    first = n * (n - 1) // 2
    second = first * (2 * n - 1) // 3
    third = first * first

    # Each rack has 8i+1 slots. Its odd weights sum to (8i+1)^2.
    area = 64 * second + 16 * first + n
    # Centered squared distances sum to twice the squares from 1 to 4i.
    error = (128 * third + 48 * second + 4 * first) // 3 - 19 * (8 * first + n)
    adjustment, volume = _small_totals()

    # Only i=1 survives, with two releases of lengths n+8 and n+10.
    release = -(n + 8) * (n + 9) - (n + 10) * (n + 11) // 2
    return (
        (
            "rack-area",
            "sum(2*j+1 for i in range(1000000000000000) for j in range(8*i+1))",
            {}, area,
        ),
        (
            "rack-error",
            "sum((j-4*i)*(j-4*i)-credit for i in range(1000000000000000)"
            " for j in range(1+3*i+i+4*i))",
            {"credit": 19}, error,
        ),
        (
            "stage-adjustment",
            "sum((e-c)*(a-b)+(-3)*d for a in range(4) for b in range(a+1)"
            " for c in range(2*a+b) for d in range(b+c+1) for e in range(2*b+3*c+d+1))",
            {}, adjustment,
        ),
        (
            "stage-volume",
            "sum((a+1)*(b+1)*(c+1)*(d+1)*(e+1) for a in range(4) for b in range(1+a)"
            " for c in range(a+b+a) for d in range(1+c+b) for e in range(c+b+d+2*c+b+1))",
            {}, volume,
        ),
        (
            "pilot-count",
            "sum(1 for a in range(1) for b in range(1000000000000000+8*a)"
            " for c in range(b+2*a) for d in range(c+5*a) for e in range(d+3*a))",
            {}, comb(n, 4),
        ),
        (
            "route-orders",
            "sum(d*(d-1)*(d-2)*(d-3)*(d-4)*(d-5) for a in range(1000000000000000)"
            " for b in range(a) for c in range(b) for d in range(c))",
            {}, 720 * comb(n, 10),
        ),
        (
            "zero-release",
            "sum((fee-j)*(k-i) for i in range(1) for j in range(i+i)"
            " for k in range(1000000000000000+8*i+2*j))",
            {"fee": -7}, 0,
        ),
        (
            "one-release",
            "sum((j-2)*(k+1) for i in range(2) for j in range(2*i)"
            " for k in range(3*i+j+5*i+j+1000000000000000))",
            {}, release,
        ),
    )
