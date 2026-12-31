"""Split counts with a short final choice of route, tariff or tag."""

from math import comb


def cases():
    n = 10**15
    # Enumerate small fixtures by the sizes of the two parts, without
    # visiting the total size first. The tag is chosen before its tier.
    priority = sum(
        7*(left+1) - right*(tag+1) + tier
        for left in range(17)
        for right in range(17-left)
        for tag in range(4)
        for tier in range(tag, 4)
    )
    # Both book sections must be nonempty. Combine the three finishing
    # options for each pair of lengths in a single count.
    binding = sum(
        3*front*back - 24
        for front in range(1, 31)
        for back in range(1, 32-front)
    )
    return (
        (
            "two-depots",
            "sum((s+1)*(u-s+1)*(r+1) for u in range(limit) for s in range(u+1) for r in range(2))",
            {"limit": n},
            3 * comb(n+3, 4),
        ),
        (
            "imbalance",
            "sum((2*s-u)*(2*s-u)*(1-2*r) for u in range(1000000000000000)"
            " for s in range(u+1) for r in range(3))",
            {},
            -6 * comb(n+2, 4),
        ),
        (
            "three-centres",
            "sum((a+1)*(b-a+1)*(u-b+1)*(r+1)*(t+1) for u in range(lots)"
            " for b in range(u+1) for a in range(b+1) for r in range(2) for t in range(2*r+1))",
            {"lots": n-2},
            13 * comb(n+3, 6),
        ),
        (
            "coupon-runs",
            "sum(((u-s)*credit+s*debit)*(t+1)-fee for u in range(orders)"
            " for s in range(u+1) for a in range(2) for b in range(3) for t in range(3*a+2*b))",
            {"orders": n, "credit": -11, "debit": 7, "fee": 2},
            -4 * 62 * comb(n+1, 3) - 42 * comb(n+1, 2),
        ),
        (
            "no-markers",
            "sum((p+1)*(u-p+1)-(t+1) for u in range(total) for p in range(u+1)"
            " for q in range(1) for t in range(4*q))",
            {"total": n-11},
            0,
        ),
        (
            "sample-rebate",
            "sum(s*(s-1)*(s-2)*(u-s)*(u-s-1)*(u-s-2)*(r-3)"
            " for u in range(batch) for s in range(u+1) for r in range(3))",
            {"batch": n-1},
            -216 * comb(n, 8),
        ),
        (
            "priority-tags",
            "sum(rate*(p+1)-(u-p)*(t+1)+a for u in range(17) for p in range(u+1)"
            " for a in range(4) for t in range(a+1))",
            {"rate": 7},
            priority,
        ),
        (
            "book-binding",
            "sum((u-j)*(j+1)+ -4*(k+1) for u in range(31) for j in range(u) for k in range(3))",
            {},
            binding,
        ),
    )
