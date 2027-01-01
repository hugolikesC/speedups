"""Pack handling charges for a rising, falling or fixed stock balance.

Each charge uses the same whole-pack count several times. Some copies are
identical and others reorder the affine numerator. Offsets around multiples
of the pack size exercise exact fills and rounding below zero.
"""

from random import Random


_LINES = (
    ("step * x + bias", "bias + x * step", "(step * x) + bias"),
    ("-step * x + bias", "bias - step * x", "bias - x * step"),
    ("0 * x + bias", "bias + 0 * x", "x * 0 + bias"),
)

_CHARGES = (
    "rate * {a} + x * {a}",
    "rate * ({a} + {b}) - x",
    "{a} * {b} + rate * {c}",
    "({a} - x) ** 2 + rate * {b}",
    "{a} * (x + rate) - {b} * x + {c} ** 2",
    "({a} * {b} + x) * (rate - {c})",
    "x ** 2 * {a} + rate * {b} ** 2 - x * {c}",
    "{a} ** 3 - 3 * {b} * {c} + rate * x",
)


def cases(seed):
    rng = Random(seed)
    short = (0, 1, 2, 7, 8, 19, 37, 80)
    for kind, lines in enumerate(_LINES):
        for i, charge in enumerate(_CHARGES):
            size = rng.randint(2, 19)
            step = rng.randint(1, 11)
            rate = rng.randint(1, 9)
            offsets = (-size - 1, -size, -1, 0, 1, size - 1, size, size + 1)
            bias = offsets[(i + kind) % len(offsets)]
            large = 10**15 if i == 7 else rng.randint(10**12, 10**15 - 1)
            # Alternate literal and parameter divisors at both scales.
            for scale, n in enumerate((short[(i + 3 * kind) % len(short)], large)):
                params = {"n": n, "bias": bias, "rate": rate}
                if kind != 2:
                    params["step"] = step
                divisor = str(size)
                if (scale + i + kind) % 2:
                    divisor = "size"
                    params["size"] = size
                a, b, c = (f"(({line}) // {divisor})" for line in lines)
                price = charge.format(a=a, b=b, c=c)
                yield f"sum({price} for x in range(n))", params
