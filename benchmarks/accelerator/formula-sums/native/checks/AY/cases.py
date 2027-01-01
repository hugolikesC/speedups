"""Distinguish a positive divisor from an expression with the same value."""

from random import Random


def cases(seed):
    rng = Random(seed)
    unit = rng.randint(3, 97)
    offset = rng.randint(1, 999)
    limit = 10**15

    # A bad divisor still matters when the numerator or the final term is zero.
    for d in (0, -1, -unit, -limit, 1, unit, limit):
        for source in (
            "x//d",
            f"(3*x - {offset}) // (((d)))",
            "0 // d",
            "0 * ((x + 2) // d)",
            "((x//d) - (x//d)) * x",
            "(-x // d)**3",
        ):
            yield source, {"d": d}, False

    # Parentheses alone preserve the name. Signs or arithmetic may produce
    # positive, negative or zero values but are no longer a bare name.
    for right in (
        "den_1", "((den_1))", "+den_1", "-den_1", "(-(-den_1))",
        "(den_1 + 0)", "(den_1 - den_1)", "(1 * den_1)", "(0 * den_1)",
        "(den_1 ** 2)", "(den_1 // 1)", "(x - x + den_1)",
    ):
        for d in (unit, -unit):
            yield f"({offset} - x) // {right}", {"den_1": d}, False

    # The second denominator can equal the first under a different name.
    # Include cancellation and a forbidden floor inside another numerator.
    for d2 in (0, -unit, unit, unit + 1):
        for source in (
            "(x // d) + (x // d2)",
            "(x // d2) * (x // d)",
            "((x + 1) // d) - ((1 + x) // (d2))",
            "(x // d) - 0 * (x // d2)",
            "((x // d2) - (x // d2) + x) // d",
            "x // d // d2",
        ):
            yield source, {"d": unit, "d2": d2}, False

    # Move products, signs and powers across the division boundary.
    for source in (
        "x // 2 + 1", "x // (2 + 1)",
        "x // (2) * 3", "x // (2 * 3)",
        "(x // 2)**3", "x // 2**3",
        "-(x // 3)", "x // (-3)",
        "x // 0", "x // (00)", "x // 03", "x // (0*x + 3)",
        f"x // ({unit})", f"x // ({unit} - {unit})",
        f"(x // {limit})**2", f"x // {limit + 1}",
    ):
        yield source, {}, False

    # A grid allows signed coefficients, but no floors even when multiplied by zero.
    for d in (0, -unit, unit):
        yield "x - d*y", {"d": d}, True
        yield "(x + y) // d", {"d": d}, True
        yield "y + 0 * (x // (d))", {"d": d}, True
        yield "(x - y)**2 + d", {"d": d}, True
