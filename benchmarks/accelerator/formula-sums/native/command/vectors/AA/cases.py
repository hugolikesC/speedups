"""Integer rate changes with quadratic discriminants just off a square."""

from random import Random


def cases(seed):
    """Pair short, directly checkable ranges with large integer boundaries."""
    rng = Random(seed)
    for wide in (False, True):
        gap = rng.randrange(10**15 - 10000, 10**15) if wide else rng.randint(12, 78)
        fee = rng.randint(7, 350)
        stop = 3 * (gap // 4)
        radius = rng.randint(27000000, 31000000) if wide else 0
        center = radius + rng.randint(-2, 2) if wide else rng.randrange(1, gap)

        for shift in (-1, 0, 1):
            # D = gap**2 + 4*shift. Both unperturbed roots are billed.
            for op in ("<", "<="):
                yield (
                    f"sum(fee + x**3 if x*(x - gap) {op} shift else 2*x - fee for x in range(n))",
                    dict(n=gap + 1, gap=gap, shift=shift, fee=fee),
                )

            # D = (stop-3)**2 - 12*shift. The larger root at shift zero
            # lies exactly on the exclusive end of the range.
            for op in (">", ">="):
                yield (
                    f"sum(fee - x**2 for x in range(n) if shift {op} (x - 1)*(stop - 3*x))",
                    dict(n=stop // 3, stop=stop, shift=shift, fee=fee),
                )

            # D = (2*radius)**2 - 4*shift, including a double root
            # and both signs of the discriminant on short ranges.
            for op in ("==", "!="):
                yield (
                    f"sum(x + fee if area - (x - center)**2 {op} shift else -x**2 for x in range(n))",
                    dict(n=gap, area=radius**2, center=center, shift=shift, fee=fee),
                )

        # Opposite parities give D = (2*t)**2 + 1 and (2*t+1)**2 - 1.
        # Place the last integer on either side of the upper root.
        t = gap // 2
        for i, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
            n = i if not wide and i < 2 else 2*t + 1 + i % 2
            yield (
                f"sum(fee*x + 1 for x in range(n) if x**2 + t {op} (2*t + 1)*x)",
                dict(n=n, t=t, fee=fee),
            )
            yield (
                f"sum(x**2 + fee if t*(2*x + 1) {op} x*x else 1 - x for x in range(n))",
                dict(n=n, t=t, fee=fee),
            )
