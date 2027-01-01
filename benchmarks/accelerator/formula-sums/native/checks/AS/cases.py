"""Power chains, products and floor division at arithmetic grammar boundaries."""

from random import Random


def cases(seed):
    rng = Random(seed)
    factor = rng.randrange(2, 10)
    shift = rng.randrange(1, 20)
    d = rng.randrange(2, 16)

    # Power binds more tightly than a leading sign. A right-associated
    # chain has an expression in the exponent even for a constant base.
    for u, params, grid in (
        ("x", {}, False),
        ("(x-y)", {}, True),
        ("coeff", {"coeff": -factor}, False),
        ("(x//d)", {"d": d}, False),
    ):
        for expr in (
            f"-{u}**2", f"(-{u})**2", f"{u} ** ((3))",
            f"{u}**2**3", f"{u}**(2**3)", f"({u}**2)**3",
            f"{u}**2 * -{u}", f"{u} * {u}**2", f"{u}**2 * {u}**2",
        ):
            yield expr, params.copy(), grid

    # Keep the numerator fixed and move parentheses across //, * and **.
    # A second ungrouped floor can divide the entire preceding product.
    num = f"({factor}*x - {shift})"
    for divisor, params in ((str(d), {}), ("(step_2)", {"step_2": d})):
        line = f"{num} // {divisor}"
        for expr in (
            f"{line}**2", f"({line})**2", f"{num}**2 // {divisor}",
            f"3 * {line}", f"3 * ({line})",
            f"2**3 * {line} - ({line})", f"2**3 * ({line}) - ({line})",
            f"{line} * x**2", f"{line} * {line}", f"{line} * ({line})",
            f"{line} // {divisor}", f"({line}) // {divisor}",
            f"{num} // ({divisor} // {divisor})",
            f"{line} * 2 // {divisor}", f"{line} * (2 // {divisor})",
            f"{line} + ({line})**3", f"-({line})**2", f"(-{line})**2",
        ):
            yield expr, params.copy(), False

    # Identical text can name one or two different floor schedules.
    # Cancellation must not hide a nested floor or a different divisor.
    for other in (d, d + 1):
        for expr in (
            "x//d + x//other", "x//d * x//other", "x//d * (x//other)",
            "(x//d)**2 * (x//other)", "(x//d) * (x//other)**2",
            "(x//d - x//d + x)//other", "x//d - 0*(x//other)",
            "(x//d)**2 - (x**2 - x*x + x)//other",
        ):
            yield expr, {"d": d, "other": other}, False

    # Check both coordinate modes, including powers outside a floor.
    for grid in (False, True):
        for expr in ("x**2*y", "(-y)**3", "(x//3)**2", "x * (x//3)**2"):
            yield expr, {}, grid
    for value in (-d, 0, 1, d):
        yield "((x+2)//scale)**3", {"scale": value}, False

    # Separate intermediate overflow from cancellation, and literal
    # operands from arithmetic that happens to have the same value.
    for expr in (
        "100000**3", "100001**3 - 100001**3", "(100000 - 100000)**3",
        "(10**2)**3", "10**2**3", "x**(1+1)", "x**+2", "x**-2",
        "x**02", "x//03", "x//(+3)", "x//(1+2)", "x//-3",
        "x**2//3**2", "x**(2//1)", "(x//1)**2//1",
        "0 * (x**3) * x", "0 * (x**3 * x)", "x**2 3", "x//2 3",
    ):
        yield expr, {}, False
