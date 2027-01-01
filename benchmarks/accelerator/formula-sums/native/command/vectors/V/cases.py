"""Switch tariffs where a rising quote and a falling allowance cross.

The first three comparisons place a tie or a one-unit difference at x=1.
Even the difference of the slopes stays within the coefficient limit.
A fourth comparison cancels large terms to move the switch far inside
the billing period. The last pair of lines starts at a shared intercept.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    bound = 10**15
    for large in (False, True):
        price = "fee + rate*x**3" if large else "fee + rate*x**2"
        for i, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
            n = bound - rng.randrange(1000) if large else rng.randint(4, 80)
            rates = dict(fee=rng.randint(10, 500), rate=10**6 - rng.randrange(500))
            drift = rng.randint(1, 4096)
            steep = bound - drift

            # The two slopes differ by exactly the full bound.
            yield (
                f"sum({price} if steep*x {op} cap - drift*x else -fee for x in range(n))",
                dict(rates, n=n, steep=steep, cap=bound, drift=drift),
            )

            # Reverse the direction and put the crossing just after day one.
            yield (
                f"sum({price} for x in range(n) if cap - steep*x {op} x*drift)",
                dict(rates, n=n, steep=steep - 1, cap=bound, drift=drift),
            )

            # Split both the slope and the intercept between the operands.
            # The crossing is now just before day one.
            rise = bound // 2 + drift
            low = rng.randint(1, 900)
            yield (
                f"sum({price} if rise*x - low {op} high - fall*x else fee - rate for x in range(n))",
                dict(rates, n=n, rise=rise, fall=bound - rise, low=low, high=bound - 1 - low),
            )

            # The net slopes are +1 and -1. Vary ties and half-day crossings.
            target = 2 * (n // 2) - (i % 2)
            yield (
                f"sum({price} if full*x - near*x {op} target + near*x - full*x "
                "else fee - 1 for x in range(n))",
                dict(rates, n=n, full=bound, near=bound - 1, target=target),
            )

            # At the shared negative intercept, only the relation decides.
            count = bound if large else (0, 1, 2, 3, 79, 80)[i]
            yield (
                f"sum({price} for x in range(n) if base - fall*x {op} base + rise*x)",
                dict(rates, n=count, base=-bound, fall=rise, rise=bound - rise),
            )
