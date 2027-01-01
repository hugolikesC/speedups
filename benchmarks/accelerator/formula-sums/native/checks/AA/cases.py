"""Check whether separate floor divisions have the same affine coefficients."""

from random import Random


def cases(seed):
    rng = Random(seed)
    edge = 10**15 - 1
    triples = (
        (rng.randint(2, 50), -rng.randint(3, 80), rng.randint(2, 19)),
        (-rng.randint(2, 50), rng.randint(3, 80), rng.randint(2, 19)),
        (0, 0, 1),
        (1, -1, 1),
        (edge, -edge, edge),
        (-edge, edge, 2),
    )
    named = "((a*x+b)//d)"
    swapped = "((b+x*a)//d)"
    for slope, offset, divisor in triples:
        fixed = f"(({slope}*x+({offset}))//{divisor})"
        params = dict(a=slope, b=offset, d=divisor)

        # Equivalent numerators can emerge only after collecting like terms.
        pair = f"{fixed} + 2 * {named}"
        for source in (
            pair,
            f"(x-{fixed})*{swapped}",
            f"({fixed}+(((a-1)*x+x+b)//d))**2",
            f"{fixed}**3 - ((a*x+(b+x*x)-x*x)//d)",
            f"(-{fixed}+((b-(-x)*a)//d))*x**2",
            f"{named}+{fixed}-{swapped}",
        ):
            yield source, params.copy(), False

        # Change just one field. Even terms that cancel must agree.
        changed_a = dict(params, a=slope + 1)
        changed_b = dict(params, b=offset - 1)
        changed_d = dict(params, d=divisor + 1)
        yield pair, changed_a.copy(), False
        yield f"{named}+{fixed}", changed_b.copy(), False
        yield f"{fixed}*{swapped}", changed_d, False
        yield f"{fixed}+({named}-{named})", changed_b, False
        yield f"({fixed}-{fixed})*{named}", changed_a, False
        yield f"{fixed}+{swapped}-((a*x+b)//{divisor + 1})", params, False

    # Equal quotients alone do not imply identical triples. Also test a
    # nested floor that disappears algebraically and invalid second divisors.
    for source in (
        "((2*x+2)//6) - ((x+1)//3)",
        "((x-x+7)//4) + (6//4)",
        "((9*x-9)//3) - ((3*x-3)//1)",
        "((x//3)-(x//3)+x)//3",
        "((x//1)*0+x)//1",
        "((x+3)//4) + ((x+3)//0)",
        "((x+3)//4) + ((x+3)//04)",
        "((x+3)//4) + ((x+3)//(2+2))",
        "((x+3)//4) + ((x+3)//(4))",
        "((x+3)//4) + ((x+3)//4)**2 + x",
        "((x+1)//3) - (((x**2-x*x)+1+x)//3)",
        "((x-2)//7) + ((x-2+x*x)//7)",
    ):
        yield source, {}, False

    # In grid mode y is available, but even a canceled floor is forbidden.
    for source in (
        "x*x+x+1",
        "x*y",
        "(x-y)**3",
        "(x**2+y)**2",
        "(x+2)//3",
        "(x//5) + (x//5)",
        "y + (x//2)",
        "x + (x//7)*0",
    ):
        for grid in (False, True):
            yield source, {}, grid
