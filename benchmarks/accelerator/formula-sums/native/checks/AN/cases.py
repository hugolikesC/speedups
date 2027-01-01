"""Constant floor numerators and repeated uses of the same rounded line."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    divisor = rng.randint(3, 1000)
    samples = (
        (0, 1), (0, divisor), (divisor - 1, divisor), (-divisor - 1, divisor),
        (limit, limit), (-limit, rng.randint(2, 99)),
        (rng.randint(-limit, limit), rng.randint(2, limit)),
    )
    for value, unit in samples:
        params = {
            "base": value, "unit": unit, "unit_2": unit, "zero": 0,
            "slope": rng.randint(1, limit),
            "other": unit + 1 if unit < limit else 1,
            "changed": value + 1 if value < limit else value - 1,
        }
        # The same constant can be literal, affine with cancelling slopes,
        # or the remainder after cancelling two cubics.
        a = f"(({value}) // {unit})"
        b = "((slope*x - x*slope + base) // (unit))"
        c = f"((x**3 - x*x*x + base) // (({unit})))"
        for source in (
            a,
            f"-{a} + {b} - (base // unit_2)",
            f"({a} + x) * ({b} - x) * {c}",
            f"({a} - {c} + x) ** ((3))",
            f"{a}**2 * x - {b} * (base//unit_2) * x",
            f"{a}**3 - {c} * {b} * {a}",
            f"(zero * x**3 + base) // unit + {a}",
            # Equal quotients do not make distinct triples interchangeable.
            f"{a} + (base // other)",
            f"(changed // unit) - {b}",
            f"zero * {a} + ((x + base) // unit)",
            # Vanishing coefficients must not hide a nested floor.
            f"({a} - {b} + base) // unit",
            f"((zero * {c}) + x) // unit_2",
            f"({a} - {a}) ** 2 // {unit}",
        ):
            yield source, params.copy(), False

    # Exact zero, different divisors, sign precedence and invalid operands.
    for source in (
        "0//2 + (x-x)//2", "0*x//7 + 0//7", "0*(x//4) + x//4",
        "(0//5)**2 * (0//5)", "(0//5)**3 * (0//5)",
        "(0//3) - (0//6)", "1//4 + 2//4", "(-3)//2 + (-4)//2",
        "-(3//2) + (-3)//2", "-3//2 + (0-3)//2",
        "(0//3)*0//3", "(0//3) + (0//0)", "0//(+2)", "0//(2+0)",
        "00//2", "0//01", "(0//2)**(-2)", "(0//2)**2**3",
        "(1000000000000000 + 1 - 1)//2", "(x**2 - x*x)//3 + 0//3",
    ):
        yield source, {}, False

    # Grid mode reserves both variables and forbids even constant floors.
    for source in ("x*y**2", "(x-x)*y + 0", "0//1", "0*(0//1)", "y + (x-x)//2"):
        yield source, {}, True
