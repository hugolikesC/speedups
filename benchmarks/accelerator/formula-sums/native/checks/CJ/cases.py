"""Decimal divisors and powers at different depths in integer sums."""

from random import Random


def _nest(text, depth):
    return "(" * depth + text + ")" * depth


def cases(seed):
    rng = Random(seed)

    # Move parentheses between the divisor, the quotient and the exponent.
    divisors = (1, 2, 11, 100, 1001, rng.randint(2000, 99999), 10**15 - 1, 10**15)
    for depth, d in enumerate(divisors, 1):
        scale = rng.choice((-11, -3, 1, 7, 12))
        shift = rng.randint(-50, 50)
        numerator = f"({scale}*x + ({shift}))"
        divisor = _nest(str(d), depth)
        floor = f"({numerator} // {divisor})"
        power = str(2 + depth % 2)
        yield f"{floor} ** {_nest(power, 9 - depth)}", {}, False
        yield f"-{floor}**{power} + x", {}, False
        yield f"({floor} + 2*x) ** (({power}))", {}, False

        # Compare literal and named divisors, both equal and one unit apart.
        named = "((scale*x + shift) // ((pack_size)))"
        params = {"scale": scale, "shift": shift, "pack_size": d}
        yield f"{floor} * ({named} ** ((2)))", params.copy(), False
        params["pack_size"] = d - 1 if d > 1 else 2
        yield f"({floor} + {named}) ** 2", params, False

    # Grouping cannot turn an expression into a positive decimal literal.
    for divisor in ("0", "00", "01", "0007", "+5", "-5", "3 + 2", "2**3",
                    "x", "1000000000000001", "9" * 35, "0" * 34 + "5"):
        yield f"((x - 1) // (({divisor}))) ** ((3))", {}, False

    # A parameter or computed value can equal two without being a literal.
    for power in ("0", "1", "4", "02", "0003", "+2", "-3", "1 + 1", "p"):
        params = {"p": 2} if power == "p" else {}
        yield f"(((x+1)//(12)) ** ((({power}))))", params, False

    # Moving a closing parenthesis changes the base or the divisor.
    for power in (2, 3):
        yield f"((x+1)//7)**{power}", {}, False
        yield f"((x+1)**({power}))//((7))", {}, False
        yield f"(x+1)//((7)**({power}))", {}, False
        yield f"(-((x+1)//7)) ** (({power}))", {}, False
        yield f"-(((x+1)//7) ** (({power})))", {}, False
        yield f"((x+1)//(7)) * (x**({power}))", {}, False
        yield f"((x+1)//((7)* (x**({power}))))", {}, False
        yield f"((x-y)**(({power})))", {}, True
        yield f"((x-y)//((7)))**({power})", {}, True

    # Hidden nested floors and cancellation in an otherwise affine numerator.
    q = "((x - 3) // ((13)))"
    yield f"(({q} - {q}) + x) // ((11))", {}, False
    yield f"((0 * {q}) + x) // ((11))", {}, False
    yield "((x**((2)) - x*x) + x) // ((11))", {}, False
    yield "((x+1)//((11))) + ((x+1)//(11))", {}, False

    # Cubing the leading coefficient just reaches or exceeds the limit.
    for a in (100000, 100001, -100000, -100001):
        yield f"(({a}*x + y)) ** ((2))", {}, True
        yield f"(({a}*x + y)) ** ((3))", {}, True

    # Long runs of closing parentheses on either side of the power operator.
    for depth in (16, 48, 96, 152):
        yield f"((x+5)//{_nest('13', depth)})**2", {}, False
        yield f"(x-y)**{_nest('3', depth)}", {}, True
