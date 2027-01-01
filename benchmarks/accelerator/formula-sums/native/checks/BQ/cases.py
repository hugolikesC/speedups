"""Check whole identifiers, per-fragment bindings and the two meanings of y."""

from random import Random


def cases(seed):
    rng = Random(seed)

    # Numeric suffixes and underscores belong to the name. Remove just
    # one binding and leave all its shorter and longer neighbors intact.
    for stem in ("fee", "unitCost", "delivery_adjustment_" + str(rng.randrange(100))):
        names = [stem + suffix for suffix in ("", "1", "10", "_1", "_", "x", "y")]
        names.append(stem.upper())
        params = dict(zip(names, rng.sample(range(-12, 13), len(names))))
        base, one, ten, sub, tail, left, right, upper = names
        for text in (
            f"{base}*x + {one} - {ten}",
            f"({one} + {ten} * x)**2 - {sub}",
            f"{tail} - {sub} + {upper}*x",
            f"{left}*x**3 + {right}*x",
            f"{base}01 + x",
            f"{one}x - {left}",
            f"0 * {ten}_",
            f"{one} {ten}",
        ):
            yield text, params.copy(), False
        shared = f"{ten}*x + {one} - {base}"
        yield shared, params.copy(), False
        for missing in (base, one, ten):
            yield shared, {k: v for k, v in params.items() if k != missing}, False

    # Only the standalone lowercase y becomes an input on a grid.
    names = ("x0", "x00", "x1", "x_1", "y0", "y1", "X", "Y")
    axes = dict(zip(names, rng.sample(range(1, 16), len(names))))
    for text in (
        "x0 + x00*x - x1",
        "x_1*x + X - Y",
        "y0 + y1*x",
        "X*x + Y*y",
        "x*y + x0*y0",
        "x0y0 - x0*y0",
        "(y-y)*x",
        "(x1*y + y1*x)**3",
        "(x + y0)//y1",
        "((x + y0)//y1) - y",
        "x//Y + x//y1",
        "x//y",
    ):
        yield text, axes.copy(), False
        yield text, axes.copy(), True

    # Similar spellings do not make the reserved outer names available.
    names = ("sum_", "sum1", "summary", "Sum", "range1", "rangeEnd", "ranges", "Range")
    outer = dict(zip(names, rng.sample(range(1, 20), len(names))))
    for text in (
        "summary*x + sum_ - sum1",
        "range1*x**2 + rangeEnd*x + ranges",
        "Sum + Range",
        "sum1//range1",
        "sum + sum1",
        "range - rangeEnd",
        "sum_ - sum_ + sum",
        "x//range",
        "sum10 - sum1",
        "rangeend + Range",
    ):
        yield text, outer.copy(), False

    # Different symbols may describe the same floor. A change to any
    # member of its evaluated triple matters, even under cancellation.
    a, b, d = rng.randint(-9, 9), rng.randint(-20, 20), rng.randint(2, 12)
    line = {"a": a, "a1": a, "a10": a + 1, "b": b, "b1": b,
            "d": d, "d1": d, "d10": d + 1}
    first = "((a*x+b)//d)"
    for other in (
        "(a1*x+b1)//d1",
        "(b1+x*a1)//((d))",
        "(a10*x+b1)//d1",
        "(a1*x+b1+1)//d",
        "(a1*x+b)//d10",
        "(a*x+b)//d11",
        "(a*x+b)//(d1+0)",
    ):
        yield f"{first} - ({other})", line.copy(), False
        yield f"0*{first} + ({other})", line.copy(), False

    # A value of two or three is a legal divisor but cannot turn a
    # parameter into a literal exponent. Reuse the spelling across calls.
    for value in (2, 3, 0, -2):
        scope = {"p": value, "p1": 2, "p10": 3}
        for text in ("x//(p)", "x**(p)", "x**2 + p1*x + p10", "x//p1"):
            yield text, scope.copy(), False
