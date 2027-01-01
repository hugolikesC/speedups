"""Cable allowance in centimetres for wired seats in a tapered auditorium.

Each whole seat gets a separate lead from a front distribution panel.
Each row farther back adds one row pitch to the allowance per seat.
"""

import random as _random


SOURCE = "sum((front + (spare - taper*x)//span) * (lead + pitch*x) for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    # The room loses taper seat widths between the first and last rows.
    # The spare fraction of a seat width at the front is spare/span.
    # A single row has no intervening gaps and uses one as its unit.
    span = max(1, n - 1)
    return {
        "n": n,
        "front": rng.randint(20, 48),
        "spare": rng.randrange(span),
        "taper": rng.randint(2, 9),
        "span": span,
        "lead": rng.randint(120, 460),
        "pitch": rng.randint(74, 110),
    }


def typed(params):
    # y is the signed change in whole seats relative to the front row.
    front, lead, pitch = params["front"], params["lead"], params["pitch"]
    c = (front * lead, front * pitch, lead, 0, pitch, 0, 0, 0, 0, 0)
    return params["n"], -params["taper"], params["spare"], params["span"], c


def direct(params):
    unit = params["span"]
    width = params["front"] * unit + params["spare"]
    taper = params["taper"]
    lead, pitch = params["lead"], params["pitch"]
    total = 0
    for row in range(params["n"]):
        seats = (width - row * taper) // unit
        total += seats * (lead + row * pitch)
    return total
