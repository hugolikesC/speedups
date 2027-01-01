"""Compare named integer coefficients with literal spellings in short polynomials."""

from random import Random


def _twins(pattern, grid=False, **values):
    names = {k: k for k in values}
    # A negative replacement must remain one operand under exponentiation.
    literals = {k: str(v) if v >= 0 else f"({v})" for k, v in values.items()}
    yield pattern.format(**names), values, grid
    yield pattern.format(**literals), {}, grid


def cases(seed):
    rng = Random(seed)
    a = rng.randint(2, 19)
    b = rng.randint(21, 58)
    d = rng.randint(3, 17)
    limit = 10**15

    # Related names refer to different coefficients. Include zero, signs,
    # products with both axes, and powers with and without a unary minus.
    yield from _twins("{gain}*x + {gain2} - {gain_2}*x", gain=a, gain2=b, gain_2=-a)
    yield from _twins("(-{A}*x + {a})**3", A=-a, a=b)
    yield from _twins("-{bias}**2*x + {bias}**3", bias=-b)
    yield from _twins("(-{bias})**2*x - (-{bias})**3", bias=-b)
    yield from _twins("x**3 - {z}*x**2 + {unit}", z=0, unit=1)
    yield from _twins("x * (x - {k}) * (x + {k})", k=a)
    yield from _twins("({x1}*x-{y1}*y)**(3)", True, x1=a, y1=b)
    yield from _twins("({p}*x+y)*({q}*y-x)**2", True, p=-a, q=b)
    yield from _twins("x*({row_2}-y)+({row}*y)**2", True, row=a, row_2=-b)
    yield from _twins("({x_} + x) * ({y_} - y) * (y-x)", True, x_=-a, y_=b)
    yield from _twins("({u}*x+{v}*y)**2 * (x+y)**2", True, u=a, v=-b)
    yield from _twins("({offset} + x*x)**3", offset=b)

    # The limit applies after each operation, even if a later term cancels.
    for value in (limit, -limit):
        step = 1 if value > 0 else -1
        yield from _twins("{cap}*x - {cap}*x", cap=value)
        yield from _twins("({cap}+{tick})-{tick}", cap=value, tick=step)
        yield from _twins("({cap}*x - {tick}*x) + {tick}*x", cap=value, tick=step)
        yield from _twins("{cap}*x*y + {tick}*x*y", True, cap=value, tick=step)
    for root in (100000, 100001, -100000, -100001):
        yield from _twins("({scale}*x)**3", scale=root)
    for root in (31622776, 31622777):
        yield from _twins("({scale}*y)**2", True, scale=root)

    # A named divisor is legal. A named exponent with the same value is not.
    for power in (2, 3):
        yield from _twins("(x+1)**({power})", power=power)
        yield from _twins("(x+1)//({power})", power=power)
        yield from _twins("x*y**{power}", True, power=power)
    for width in (d, 1, 0, -d):
        yield from _twins("(({slope}*x+{shift})//({width}))*x", slope=a, shift=-b, width=width)
    yield from _twins("(x+{start})//{size}", True, start=b, size=d)
    yield from _twins("((x//{step})-(x//{step}))//{step}", step=d)
    yield from _twins("({bend}*x**2+x)//{width}", bend=a, width=d)

    # Repeated floors must agree on the evaluated triple. Scaling all three
    # entries leaves the quotient equal but still changes that triple.
    for slope in (a, -a):
        line = "((rate*x - lag)//width)"
        for other in (
            f"(({slope}*x - {b})//{d})",
            f"((x*({slope}) + (-{b}))//({d}))",
            f"((({slope - 1})*x + x - {b})//{d})",
            f"(({slope}*x - {b + 1})//{d})",
            f"(({slope + 1}*x - {b})//{d})",
            f"(({slope}*x - {b})//{d + 1})",
            f"(({2 * slope}*x - {2 * b})//{2 * d})",
        ):
            yield f"{line}**2 + x*{other}", {"rate": slope, "lag": b, "width": d}, False

    # Reject malformed numeric spellings even when an adjacent name is valid.
    yield "x + rate + 0" + str(b), {"rate": b}, False
    yield "x//00" + str(d), {}, False
    yield "x**02 + y", {}, True
    yield f"x*{limit + 1} - x", {}, False
    yield "x + gain2", {"gain": a}, False

    # Two independent sets of names can encode the very same floor. Change
    # one binding at a time while keeping the source fixed across requests.
    left = "((rate1*x+gap1)//span1)"
    right = "((gap2+x*rate2)//(span2))"
    for r, g, s in ((a, -b, d), (-a, -b, d), (a, b, d), (a, -b, d + 1)):
        params = dict(rate1=a, gap1=-b, span1=d, rate2=r, gap2=g, span2=s,
                      weight=3, credit=1)
        yield f"weight*{left}**2 - {right} + credit", params, False
    yield "((0*x+base)//period) + (0//3)", {"base": 0, "period": 3}, False
    yield "((0*x+base)//period) + (0//3)", {"base": 0, "period": 4}, False
