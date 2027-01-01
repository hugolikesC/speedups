"""Compare two fixed allowances rounded down to whole packs.

Different allowances can buy the same pack count. Include neighbours
across zero, a deficit one unit below a negative multiple, and a very
large pack one unit short of full. Rotate the empty and one-day plans
through the same comparisons used for long runs.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    for index, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
        m = rng.randint(3, 10)
        k = rng.randint(12, 24)
        q = rng.randint(2, 8)
        large = limit - rng.randint(0, 999)
        lines = (
            # A small deficit and an exact negative pack both round to -1.
            ("((0 * x + a) // m)", "((0 * x + b) // k)",
             dict(a=-1, b=-k, m=m, k=k)),
            (f"((step * x + a) // {m})", f"((step * x + b) // {k})",
             dict(step=0, a=-m * q - 1, b=-k * q)),
            ("((0 * x + a) // m)", "((0 * x - 1) // m)",
             dict(a=m - 1, m=m)),
            # Different positions within the same positive band.
            ("((step * x + a) // m)", "((0 * x + b) // m)",
             dict(step=0, a=m * q, b=m * q + m - 1, m=m)),
            ("((0 * x + 1) // 1)", "((step * x + b) // size)",
             dict(step=0, b=large - 1, size=large)),
        )
        short = (0, 1, 2, rng.randint(3, 79), 80)
        long = (limit, limit - 1, 10**12, 10**12 + 1, large)
        for j, (left, right, values) in enumerate(lines):
            guard = f"{left} {op} {right}"
            charge = (
                f"fee * (x + {left}) ** 2",
                f"x ** 3 + fee * {left}",
                f"fee + x * {left} ** 2",
                f"fee * {left} * x + {left}",
                f"(x - {left}) ** 3 - fee",
            )[j]
            slot = (index + j) % len(lines)
            for form, n in enumerate((short[slot], long[slot])):
                if (index + j + form) % 2:
                    source = f"sum({charge} if {guard} else fee - x for x in range(n))"
                else:
                    source = f"sum({charge} for x in range(n) if {guard})"
                yield source, dict(values, fee=rng.randint(2, 37), n=n)
