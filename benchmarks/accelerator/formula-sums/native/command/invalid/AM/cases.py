"""Invalid parameter labels in a handling fee calculator.

A caller supplies a loop index as a rate or copies a column label that
collides with a built-in name or keyword. Other labels begin with a digit
or underscore, contain punctuation, or exceed the 64-character limit.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 50)
    h = rng.randint(2, 12)
    fee = rng.randint(2, 25)
    zone = str(rng.randint(100, 999))

    # Both loop names are reserved, even when the loop binds only x.
    yield "sum(x + 1 for x in range(n))", {"n": n, "x": fee}
    grid = "sum(x + y for x in range(n) for y in range(h))"
    yield grid, {"n": n, "h": h, "y": fee}
    yield "sum(y * x for x in range(n))", {"n": n, "y": fee}

    for name in ("sum", "range", "class", "async", "yield", "global", "True", "None"):
        source = f"sum({name} * (x + 1) for x in range(n))"
        yield source, {"n": n, name: fee}

    # A name may occur only in a threshold or a pack size.
    for name in ("return", "if", "and"):
        yield f"sum(x for x in range(n) if x < {name})", {"n": n, name: fee}
    for name in ("with", "lambda"):
        yield f"sum(((x + 2) // {name}) for x in range(n))", {"n": n, name: fee}

    for name in ("_fee_" + zone, zone + "fee", "fee$" + zone):
        yield f"sum(x + {name} for x in range(n))", {"n": n, name: fee}

    stem = "extra_handling_fee_per_carton_for_same_day_delivery_in_zone_"
    for length in (65, 66):
        name = stem + zone.zfill(length - len(stem))
        yield f"sum({name} * x for x in range(n))", {"n": n, name: fee}
