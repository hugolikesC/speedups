"""Exact totals for eight synthetic range sums."""


def _moments(n):
    """Sums of i, i squared and i cubed for 0 <= i < n."""
    first = n * (n - 1) // 2
    return first, first * (2 * n - 1) // 3, first * first


def _crate_total(credit):
    # Use one-based edge lengths instead of zero-based indices.
    total = 0
    for a in range(1, 5):
        for b in range(1, a + 1):
            for c in range(1, b):
                for d in range(1, c + a - 1):
                    for e in range(1, d + b - 1):
                        total += a * b * c * d * e - credit
    return total


def _dock_total(fee):
    # Recover the eligible route and day indices from a pair of slots.
    total = 0
    for k in range(4):
        for l in range(7):
            for j in range(1 + k // 2, 3):
                for _ in range(max(0, l - k + 1), 5):
                    total += (l - k) ** 2 - 3 * j + fee
    return total


def cases():
    n = 10**15
    _, squares, cubes = _moments(n)
    first, second, _ = _moments(n - 1)
    price, adjustment = 7, -11
    base, rate = 23, 8
    unit, credit, fee = 19, 7, -11
    return (
        (
            "pallet-labels",
            "sum((base + i + 2 * j + 3 * k + l - m) * copies "
            "for i in range(1000000000000000) for j in range(8*i + 1) "
            "for k in range(i + 4*j + 2) for l in range(2*k + j + 3) "
            "for m in range(0))",
            {"base": 24, "copies": 6},
            0,  # No label rolls.
        ),
        (
            "retired-rates",
            "sum((k - l) * (i + 1) + fee * (m + j) "
            "for i in range(999999999999997) for j in range(1) "
            "for k in range(8*i + 3) for l in range(7*j) "
            "for m in range(i + k + l + 1))",
            {"fee": -17},
            0,  # The sole plan has j = 0. No rate tier is active.
        ),
        (
            "shelf-upgrades",
            "sum((i + 1) * (m + 1) * price + adjustment "
            "for i in range(1000000000000000) for j in range(2) "
            "for k in range(3) for l in range(j) for m in range(k + 2*l + 1))",
            {"price": price, "adjustment": adjustment},
            # Only j = 1 contributes. Six choices have weights summing to ten.
            10 * price * (n * (n + 1) // 2) + 6 * adjustment * n,
        ),
        (
            "tier-rebate",
            "sum(base + rate * (j - k) for i in range(1000000000000000) "
            "for j in range(i) for k in range(2*i))",
            {"base": base, "rate": rate},
            # The 2i squared pairs have mean difference -i/2 when i > 0.
            2 * base * squares - rate * cubes,
        ),
        (
            "riser-cable",
            "sum(unit * (k + 1) for i in range(999999999999999) "
            "for j in range(4) for k in range(8*i + 8*j))",
            {"unit": unit},
            # Sum the triangular numbers of 8(i+j) over four risers.
            unit * (128 * second + 400 * first + 472 * (n - 1)),
        ),
        (
            "nested-crates",
            "sum((i + 1) * (j + 1) * (k + 1) * (l + 1) * (m + 1) - credit "
            "for i in range(4) for j in range(i + 1) for k in range(j) "
            "for l in range(k + i) for m in range(l + j))",
            {"credit": credit},
            _crate_total(credit),
        ),
        (
            "dock-slots",
            "sum(-3 * j + fee + (l - k) * (l - k) for i in range(5) "
            "for j in range(3) for k in range(2*j) for l in range(i + k))",
            {"fee": fee},
            _dock_total(fee),
        ),
        (
            "centred-payouts",
            "sum((2 * k + 1 - i - j) * (i + bias) + j "
            "for i in range(1000000000000000) for j in range(2) "
            "for k in range(i + j))",
            {"bias": 1000000},
            # Mirrored slot corrections cancel, leaving i+1 unit bonuses.
            n * (n + 1) // 2,
        ),
    )
