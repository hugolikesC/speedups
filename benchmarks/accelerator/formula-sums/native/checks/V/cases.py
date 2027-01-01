"""Exercise coefficient limits before and after like terms cancel."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15

    # Adjacent multipliers straddle the limit. The two binomial products
    # adjust the coefficient of x*y by one in opposite directions.
    for scale in (2, -125, 100000, 2**32, rng.randint(30000000, 31000000)):
        last = limit // abs(scale)
        for gain in (last, last + 1):
            yield f"({scale}*x)*g - ({scale}*g)*x + 9", {"g": gain}, False
            yield f"{scale} * ({gain}*x - x*{gain}) + 9", {}, False
            yield f"({scale}*x + y) * ({gain}*y - x)", {}, True
            yield f"({scale}*x + y) * ({gain}*y + x)", {}, True
            yield f"({scale}*x*x + y)*({gain}*y - 1) + x*x*{scale}", {}, True

    # Mixed coefficients in squares and cubes have factors of two and three.
    for base, power, atom in ((31622776, 2, "x"), (22360679, 2, "(x-y)"),
                              (100000, 3, "x"), (69336, 3, "(x+y)")):
        for k in (base, base + 1):
            grid = "y" in atom
            term = f"({k} * {atom})"
            yield f"{term}**{power} - {term}**{power}", {}, grid
            yield f"(-{term}) ** {power} + {k}", {}, grid

    # Cross the signed 64-bit boundary and test products that become
    # zero or minus one when truncated. Move the zero factor past the product.
    for a, b in ((2**31, 2**32), (-(2**31), 2**32),
                 (2**32, 2**32), (2**32 - 1, 2**32 + 1),
                 (-(2**48), 2**16), (limit, -limit)):
        yield f"({a} * x) * ({b} * y) - ({a} * y) * ({b} * x)", {}, True
        yield f"({a}*x - x*{a}) * ({b}*y) + x*y", {}, True
        yield f"0 * ({a}) * ({b}) + x", {}, False
        yield f"({a}) * ({b}) * 0 + x", {}, False

    # Check the degree at the point of cancellation and vary product order.
    for source in (
        "(x**3 - x*x*x) * (m*y**3)",
        "x**3 * y - x * (y*x**2)",
        "m * (x*y - y*x) + m * y*x",
        "(m*x + y) - m*x + (m*y - y)",
        "m*x + (x - m*x)",
        "m*x + x - m*x",
        "((x+y)**2 - x*x - 2*y*x - y*y) * (m*x**3)",
        "(x+y)**2 * (m*x - m*y)",
        "m * ((x+y)**2 * (x-y))",
        "(m - m + 1) * (m - m - 1)",
    ):
        yield source, ({"m": limit} if "m" in source else {}), True

    # Two spellings of the same floor contribute to one coefficient.
    # Cancelled floor terms also occur inside another floor or next to a
    # floor with a different intercept.
    for slope in (-7, rng.randint(2, 99)):
        offset = rng.randint(-300, 300)
        d = rng.randint(2, 47)
        left = "((a*x+b)//d)"
        right = f"((b+x*({slope}))//{d})"
        for source in (
            f"m*({left} - {right})*m + x",
            f"m*{left} - m*{right} + {left}",
            f"m*{left} + {right} - m*{left}",
            f"m*({left} + {right}) - m*({right} + {left})",
            f"(100000*{left})**3 - (100000*{right})**3",
            f"((m*x + a*x - m*x + b)//d) - {left}",
            f"((m*x - m*x + a*x + b)//d) - {right}",
            f"({left} - {right} + x)//d",
            f"{left} - {right} + ((a*x+b+1)//d)",
        ):
            params = {"a": slope, "b": offset, "d": d}
            if "m" in source:
                params["m"] = limit
            yield source, params, False
