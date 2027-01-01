"""Arithmetic fragments with close variations at operator and grouping boundaries."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a = rng.choice(("rate", "A7", "gain_1"))
    b = rng.choice(("offset", "B3", "shift_2"))
    d = rng.choice(("units", "D5", "step_4"))
    scale = rng.choice((-1, 1)) * rng.randint(2, 13)
    bias = rng.randint(1, 23)
    width = rng.randint(2, 17)
    k = str(rng.randint(4, 29))
    line = f"({a}*x-{b})"
    rounded = f"({line}//{d})"
    plane = f"({a}*x-{b}*y)"
    constants = {a: scale, b: bias}
    divided = {**constants, d: width}

    for atom, params, grid in ((rounded, divided, False), (plane, constants, True)):
        # Binary operators can be followed by unary signs. A second product
        # operator or two consecutive operands cannot replace that sign.
        for gap in ("+", " - ", "*", "+-", "-+", "--", "*-", "*+ -", "- - + ",
                    "  ", "+*", "- *", "* *", "** *", "***", " + * -", " */ "):
            yield atom + gap + "x", params.copy(), grid

        # Check which side of a power a unary minus belongs to.
        for expression in (f"-{atom}**2", f"(-{atom})**2", f"{atom}**(3)",
                           f"{atom}**2--x", f"{atom}**+2", f"{atom}**02",
                           f"{atom}**2 3", f"{atom}**2**3"):
            yield expression, params.copy(), grid

        # Stop while an operand, exponent or closing parenthesis is pending.
        # A complete prefix must not hide an unmatched close or trailing term.
        for tail in (" +", " * -", "**", "**(", "**(2", " + (x *", " - (+)",
                     ")", ")+x", f" {k}", f" * {k} 2", f" + {k} x"):
            yield atom + tail, params.copy(), grid

    # Separating the slashes changes the token. Keep divisor grouping
    # separate from grouping the complete quotient before multiplication.
    for suffix in (f"//{d}", f" // (({d}))", f" // {k}", f" / / {d}", f"///{d}",
                   f"//({d}", f"//{d})", f"//{d} 2", f"//0{k}", "//", "//(",
                   f"//{d} *", f"//({d} + 1)", f" {d}"):
        yield line + suffix, (divided if d in suffix else constants).copy(), False

    for source in (f"{rounded}*-{k}", f"{rounded}--{rounded}",
                   f"{rounded} + {line}//({width})", f"({rounded}**2)-x",
                   f"{rounded} * (x+{k})", f"{rounded} + {line}//"):
        yield source, divided.copy(), False
    yield rounded, divided.copy(), True
    yield plane, constants.copy(), False

    # A space divides tokens. Dropping it can even turn two numbers
    # into one legal literal, or change where the operator is expected.
    for gap in ("*", " ", " + +"):
        yield a + gap + b + "*x", constants.copy(), False
    for source in ("x y", "x*y", "x++y", "x+-(-y)"):
        yield source, {}, True
    for source in ("-", "(", "(+)", "(-", "x + -", f"2 {k} + x", f"2{k} + x", f"{k} x - 1"):
        yield source, {}, False

    # Vary just the last closing delimiter even in deeply nested sums.
    for depth in (2, rng.randint(15, 28), rng.randint(100, 135)):
        for change in (-1, 0, 1):
            yield "(" * depth + "x+-" + k + ")" * (depth + change), {}, True
