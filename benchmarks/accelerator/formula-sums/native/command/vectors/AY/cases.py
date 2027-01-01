"""PACKS charges starting one unit below, on or above a negative multiple."""

from random import Random


def cases(seed):
    """Vary the floor's direction, period and use in the charge."""
    rng = Random(seed)
    d = rng.randint(11, 37)
    wide = rng.randint(500_000, 999_999)
    rate = rng.randint(2, 9)
    # Each row gives the divisor, slope, short length and charge.
    rows = (
        (2, 1, 0, "{q}"),
        (3, -1, 1, "x - 2 * {q}"),
        (d, 0, 2, "{q}**2 + x * {q}"),
        (d, d, d, f"{{q}}**3 - {rate} * x"),
        (d, -d, d + 1, "({q} + x + 1)**3"),
        (d, d - 1, d - 1, "x**2 * {q} - x * {q}**2"),
        (d, 1 - d, 2 * d, "({q} + x) * ({q} - x)"),
        (2 * d, 6, 2 * d + 1, "({q} - x)**2 + 3 * {q}"),
        (d, -2 * d - 1, 80, "({q} + 2 * x)**3 - {q}"),
        (wide, wide - 1, rng.randint(3, 79), "({q} - x) * ({q} + 1) * {q}"),
    )
    for divisor, slope, short, charge in rows:
        multiple = rng.randint(1, min(40, 999_999 // divisor))
        # The final long-run index is a multiple of the divisor. This
        # repeats the initial boundary test at the opposite end.
        long = 1 + divisor * ((10**15 - 1) // divisor)
        for n, denominator in ((short, "size"), (long, str(divisor))):
            count = f"((step*x + offset)//{denominator})"
            source = f"sum({charge.format(q=count)} for x in range(n))"
            for delta in (-1, 0, 1):
                params = {"n": n, "step": slope, "offset": delta - multiple * divisor}
                if denominator == "size":
                    params["size"] = divisor
                yield source, params
