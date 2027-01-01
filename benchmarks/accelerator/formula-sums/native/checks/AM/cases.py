"""Exercise cancellation before and after rounding an affine expression."""

from random import Random


def cases(seed):
    """Yield arithmetic fragments with nearby changes to a floor or its inputs."""
    rng = Random(seed)

    # On the left the numerator reduces to an affine expression. A nearby
    # coefficient, sign or grouping on the right leaves a higher power.
    for flat, curved in (
        ("x*x - x**2 + 7*x", "x*x + x**2 + 7*x"),
        ("-x**2+x*x-3", "(-x)**2+x*x-3"),
        ("(2*x+1)**2-4*x*x", "(2*x+1)**2-3*x*x"),
        ("x*(x-1)-x*(x+1)", "x*(x-1)-x*(1-x)"),
        ("(x+2)**3-(x-2)**3-12*x**2", "(x+2)**3-(x-2)**3-11*x**2"),
        ("x**3-x*x*x+1", "x**3-x*x+1"),
        ("(x*x-x**2)*x+2", "(x*x-x)*x+2"),
        ("(x-4)*(x+4)-x**2", "(x-4)*(x+4)+x**2"),
        ("0*(x+1)**3-7", "1*(x+1)**3-7"),
        ("(x+1)**3-x**3-3*x*x", "(x+1)**3-x**3-3*x"),
    ):
        divisor = rng.randrange(2, 30)
        for term in (flat, curved):
            yield f"({term}) // {divisor}", {}, False

    # An existing floor cannot disappear from the syntax of another floor,
    # even if its value is constant or its coefficient becomes zero.
    for term in (
        "(x//3)-(x//3)+x",
        "0*(x//7)-4",
        "((5*x-1)//4)*0",
        "(x//1)",
        "(6//3)",
        "(0//3)*x",
        "((x+8)//3)**2-((x+8)//3)*((x+8)//3)",
        "((2*x)//5)-((x+x)//5)",
        "-((9-x)//8)+((9-x)//8)+2*x",
        "(x-x)*((x+4)//9)**2",
    ):
        yield term, {}, False
        yield f"({term})//2", {}, False

    # The bound applies at each operation. These pairs differ in where
    # cancellation happens, which divisor is seen or when division occurs.
    for term in (
        "(cap*x-(cap-1)*x)//13",
        "(cap*x+x-cap*x)//13",
        "((cap-cap)*x*x+1)//cap",
        "((cap+1-1-cap)*x*x+1)//cap",
        "(x-cap)//cap",
        "(x+cap)//0",
        "(x+cap)//(7)",
        "(x+cap)//(3+4)",
        "(x+cap)//07",
        "(x+cap)//-7",
        "((x*x-x**2)+cap)//7",
        "(x*x+cap)//7-x**2",
    ):
        yield term, {"cap": 10**15}, False

    # Moving a zero outside the division cannot rescue a bad numerator.
    # Even a divisor of one must satisfy the affine and nesting rules.
    for term in (
        "(x**2*0)//3",
        "0*(x**2//3)",
        "(x**2-x*x+x)//1",
        "x**2//1",
        "x//1//1",
        "(x//1)-(x//1)",
    ):
        yield term, {}, False

    # On a grid the same cancellations are legal as polynomials alone.
    for term in (
        "(x+y)**2-x*x-2*x*y-y*y",
        "(x-y)*(x+y)-x**2+y**2+x",
        "x*y-y*x+4",
        "0*(x-y)**3",
    ):
        yield term, {}, True
        yield f"({term})//5", {}, True

    # Literal and named forms share a triple after evaluation. Scaling
    # numerator and divisor equally preserves values but changes the triple.
    for slope in (0, -1, rng.randrange(2, 21), -rng.randrange(2, 21)):
        offset = rng.randrange(-50, 51)
        width = rng.randrange(2, 25)
        args = {"step": slope, "bias": offset, "pack": width}
        literal = f"(({slope}*x{offset:+d})//{width})"
        named = "((bias + x*step) // pack)"
        scaled = f"(({2*slope}*x{2*offset:+d})//{2*width})"
        changed = f"(({slope}*x{offset+1:+d})//{width})"
        for term in (
            f"{literal} - {named}",
            f"{literal} - {named} + {scaled}",
            f"{named}**2 - {literal}*{literal} + x",
            f"({named}**2 - {literal}*{literal} + x)//3",
            f"({named}+x)**2*({literal}-x)",
            f"({named}+x)**2*({literal}-x)*x",
            f"({literal}+{named})**3 - 8*{named}**3",
            f"0*{named}+{changed}",
            f"{named}-(({slope}*x{offset:+d})//{width+1})",
            f"(x*x-x**2+step*x+bias)//pack + {literal}",
            f"(x*x+x**2+step*x+bias)//pack + {literal}",
            f"{named} - {named} + {literal}",
            f"{named} - {named} + {changed}",
        ):
            yield term, args.copy(), False
