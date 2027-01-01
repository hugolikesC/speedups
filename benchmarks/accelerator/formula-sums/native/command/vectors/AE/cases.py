"""Daily charges with fixed eligibility and narrow billing windows.

Two plans compare constant levels, one after cancelling a shared trend.
Other windows start at the excluded end of a contract, touch a single
day or fall entirely between days. Ineligible days are skipped or credited.
"""

from random import Random


def _plan(n, rate, charge, guard, filtered, **params):
    if filtered:
        source = f"sum({charge} for x in range(n) if {guard})"
    else:
        source = f"sum({charge} if {guard} else -rate for x in range(n))"
    return source, dict(n=n, rate=rate, **params)


def cases(seed):
    rng = Random(seed)
    short = (0, 1, 2, 7, rng.randint(12, 39), 80)
    long = (10**12, 10**12 + 1, 10**13, rng.randint(10**14, 5 * 10**14),
            10**15 - 1, 10**15)
    for large, lengths in enumerate((short, long)):
        for i, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
            rate = rng.randint(5, 900)
            filtered = (i + large) % 2 == 0
            change = (-1, 1, 1, -1, -1, 1)[i]

            # Move a fixed level by one unit from an exact tie.
            target = rng.randint(2, 20)
            yield _plan(lengths[i], rate, "rate", f"level {op} target",
                        filtered, level=target + large * change, target=target)

            # Both sides contain the same quadratic and linear terms.
            shift = rng.randint(-30_000_000, 30_000_000)
            guard = f"(x + shift)**2 + delta {op} x * (x + 2 * shift) + shift**2"
            yield _plan(lengths[(i + 1) % 6], rate, "rate * (x + 1)**3",
                        guard, not filtered, shift=shift, delta=(1 - large) * change)

            # A threshold at n is one day beyond the final bill.
            yield _plan(lengths[(i + 2) % 6], rate, "rate * (2 * x + 1)",
                        f"x {op} n", filtered)

            # The parabola touches zero without crossing it.
            n = lengths[(i + 3) % 6]
            pivot = rng.randint(1, 30_000_000) if large else max(0, n - 1)
            yield _plan(n, rate, "rate + x**2", f"(x - pivot)**2 {op} 0",
                        not filtered, pivot=pivot)

            # Even the nearest integer day gives a squared distance of four.
            n = lengths[(i + 4) % 6]
            mark = 4 * min(n // 2, rng.randint(1, 7_500_000)) + 2
            yield _plan(n, rate, "(x + rate) * (x + 1)",
                        f"(4 * x - mark)**2 {op} width", filtered,
                        mark=mark, width=rng.randint(1, 3))
