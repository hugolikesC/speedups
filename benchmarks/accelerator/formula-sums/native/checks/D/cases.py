"""Power binding under unary signs, especially where grouping changes validity."""

from random import Random


def cases(seed):
    rng = Random(seed)
    k = rng.randrange(2, 50)
    d = rng.randrange(2, 17)
    line = {"m": -rng.randrange(2, 15), "b": rng.randrange(1, 20), "d": d}
    q = "((m*x+b)//(d))"

    # A preceding minus lies outside a square unless grouped into the base.
    # For cubes the first two forms agree and the extra minus reverses sign.
    for base, params, grid in (
        ("x", {}, False),
        (str(k), {}, False),
        ("offset", {"offset": -k}, False),
        (f"(x - {k})", {}, False),
        ("y", {}, True),
        ("(x + 2*y)", {}, True),
        (q, line, False),
    ):
        for power in (2, 3):
            yield f"-{base}**{power}", params.copy(), grid
            yield f"(-{base}) ** ({power})", params.copy(), grid
            yield f"-(-{base})**(({power}))", params.copy(), grid

    # Binary minus, consecutive unary operators and cubic products.
    for expr in (
        "5 - -x**2", "5 - (-x)**2", "-(x ** 2)", "--x**2",
        "+ - +x**2", "(- -x)**2", "x * -x**2", "x * (-x)**2",
        "-x**2 * -x", "(-x**2)**2", "(-2**2)**2", "-2**2**2",
    ):
        yield expr, {}, False

    # The quadratic terms must cancel to leave an affine floor numerator
    # or to keep these products and powers within the degree limit.
    for head in ("-x**2+x**2", "(-x)**2+x**2", "-x**2-x**2", "(-x)**2-x**2"):
        base = f"({head}+x-{k})"
        yield f"-{base}**2", {}, False
        yield f"({base}//{d})**3", {}, False
        yield f"{base} * (-y)**2", {}, True

    # Negating a rounded result and rounding a negative numerator differ.
    # Repeated floors must agree, even when a subtraction hides a dependency.
    for expr in (
        f"-{q}**2*x", f"(-{q})**2*x", "((-(m*x+b))//d)**2",
        f"(-{q})**2 - ((b+x*m)//d)**2", f"-{q}**2 + ((-m*x-b)//d)**2",
        f"(({q}-{q}+x)//d)**2", f"-{q}**2 + (m*x+b)//(-d)",
    ):
        yield expr, line.copy(), False
    yield "-((x+1)//3)**2", {}, True
    yield "(-y)**2", {}, False

    # Switch which pair of slopes is equal by moving the minus inside.
    for term in ("-a**2", "(-a)**2"):
        for slope in (-k * k, k * k):
            expr = f"(({term}*x+1)//d) - ((slope*x+1)//d)"
            yield expr, {"a": -k, "slope": slope, "d": d}, False

    # At the coefficient limit a single change of sign can force rejection.
    for term in ("-x**2", "(-x)**2"):
        yield f"cap*x**2 + {term}", {"cap": 10**15}, False
        yield f"-cap*x**2 + {term}", {"cap": 10**15}, False
    for expr in ("-31622776**2", "(-31622777)**2", "(-100000)**3", "-100001**3"):
        yield expr, {}, False

    # Moving the zero to the end exposes a degree-four intermediate.
    yield "(-x)**2 * 0 * (-x)**2", {}, False
    yield "(-x)**2 * (-x)**2 * 0", {}, False

    # Reject signed exponents and expressions that merely equal 2 or 3.
    for exponent in ("-2", "(+2)", "--3", "02", "0", "1", "4", "(1+1)", "2**3", "(2**3)"):
        yield f"(-x) ** {exponent}", {}, False
    yield "-x ** exponent", {"exponent": 2}, False
    for expr in ("-x**", "-x* *2", "(-x)**2)", "-(x**2", "(-x)**2 3"):
        yield expr, {}, False

    # Deep wrappers preserve which side of the power owns the sign.
    depth = rng.randrange(100, 146)
    left, right = "(" * depth, ")" * depth
    yield f"-{left}x{right}**2", {}, False
    yield f"{left}-x{right}**2", {}, False
    yield f"-x**{left}3{right}", {}, False
    yield f"-x**{left}-3{right}", {}, False
