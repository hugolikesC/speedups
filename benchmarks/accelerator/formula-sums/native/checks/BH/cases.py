"""Distinguish cancellation before an arithmetic check from cancellation after it."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    k = rng.randint(2, 19)

    # A zero polynomial can suppress degree growth in the next operation.
    # Moving a pair of parentheses can put a degree-four product first.
    for grid, v in ((False, "x"), (True, "y")):
        for source in (
            f"0 * {v}**3 * {v}",
            f"0 * ({v}**3 * {v})",
            f"({v}-{v})*{v}**2*{v}**2",
            f"({v}-{v})*({v}**2*{v}**2)",
            f"({v}**3 - {v}*{v}*{v}) * ({v}+{k})**3",
            f"{v}**3*({v}+{k}) - {v}*{v}*{v}*({v}+{k})",
            f"({v}**2 - {v}*{v} + {k}*{v})**3",
            f"({v}**2 + {k}*{v})**3 - ({v}*{v})**3",
            f"(-{v}**2 + {v}*{v})**2",
            f"((-{v})**2 + {v}*{v})**2",
            f"(({v}+{k})**2 - {v}**2) * {v}**2",
            f"(({v}+{k})**2 - {v}**2) * {v}**3",
            f"({v}**3 * 0)**(3)",
            f"({v}**3)**(3) * 0",
            f"0 * ({v}**0)",
            f"0 * ({v}**(1+1))",
        ):
            yield source, {}, grid

        # Identical tokens can have either a zero or a nonzero top term.
        for gain in (0, rng.choice((-1, 1))):
            for source in (
                f"(gain * {v}**2 + {v})**3",
                f"gain * {v}**3 * ({v}+1)",
                f"gain * ({v}**3 * ({v}+1))",
            ):
                yield source, {"gain": gain}, grid

    # Total degree counts both axes, even if each individual exponent fits.
    for source in (
        "(x*y-y*x)**3",
        "(x*y)**3-(y*x)**3",
        "(x**2*y - y*x*x + x) * y**2",
        "(x**2*y - y*x*x + x*y) * y**2",
        "x**2 * (y-y) * x**2",
        "x**2 * (y*y) * 0",
        "((x+y)**2 - x*x - y*y - 2*y*x) * x**3",
        "((x+y)**2 - x*x - y*y - y*x) * x**3",
    ):
        yield source, {}, True

    # The coefficient ceiling applies at each completed operation.
    for source in (
        "cap*x + (x - x)",
        "cap*x + x - x",
        "-cap*x - x + x",
        "-cap*x - (x - x)",
        f"cap * (x - x + {k}) * 0",
        f"cap * 0 * (x - x + {k})",
        "(cap*x - cap*x + 1)**3",
        "(cap*x)**3 - (cap*x)**3",
        "cap * (x+1) * (x-1)",
        "cap * ((x+1)**2) * 0",
        "(cap-1)*x + x",
        "(cap+1)*x - x",
    ):
        yield source, {"cap": limit}, False

    # The middle coefficient is half - 2*middle. Only its final value
    # crosses the bound when middle increases by one. Try both factor orders.
    for middle in (3 * limit // 4, 3 * limit // 4 + 1):
        for source in (
            "(2*x+1)*(half*x**2-middle*x+half)",
            "(half*x**2-middle*x+half)*(2*x+1)",
        ):
            yield source, {"half": limit // 2, "middle": middle}, False

    for sign in (-1, 1):
        for root in (100000, 100001):
            yield "0 * (scale*x)**3", {"scale": sign * root}, False
            yield "(0 * scale*x)**3", {"scale": sign * root}, False

    # Zero does not excuse a bad literal, missing operand or stray token.
    for source in (
        f"0 * {limit}",
        f"0 * {limit+1}",
        f"{limit+1} - {limit+1}",
        f"0 * 0{k}",
        "0 * (x + )",
        "x - x 0",
        "0*y",
        "0*(x//0)",
    ):
        yield source, {}, False

    # Cancelling the rounded value leaves its floor identity and nesting
    # constraints in place. Compare distinct spellings of the same line.
    d = rng.randint(2, 31)
    a = rng.choice((-3, -1, 2, 4))
    b = rng.randint(-12, 12)
    line = "((a*x+b)//d)"
    same = "((b+x*a)//(d))"
    other = f"((a*x+b)//{d+1})"
    for source in (
        f"{line} - {same} + x",
        f"0 * {line} + {other}",
        f"{line} - {same} + {other}",
        f"({line} - {same}) * x**3",
        f"({line} - {same} + x) ** 3",
        f"({line}**2 - {same}**2) * x**2",
        f"{line}**2 * x**2 - {same}**2 * x**2",
        f"(0 * {line} + x) // d",
        f"({line} - {same}) // d",
        f"({line} - {same}) // 1",
        f"((x**2 - x*x + a*x+b)//d) + {line}",
        f"0 * ((x**2 + a*x+b)//d)",
        f"0 * {line} + ((a*x+b+1)//d)",
        f"0 * {line} + ((2*a*x+2*b)//{2*d})",
    ):
        yield source, {"a": a, "b": b, "d": d}, False
    for grid in (False, True):
        for divisor in (0, -d, d):
            yield "0 * ((x - x) // step)", {"step": divisor}, grid
