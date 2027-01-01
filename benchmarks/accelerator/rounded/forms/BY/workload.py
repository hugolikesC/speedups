"""Diagnostic bytes from calibrating a scanner along a marked aisle.

After each scan the cart logs every complete marker seen so far. For each
ordered triple of distinct markers, it records a calibration trial. The
first marker sets the origin, the second sets distance scale and the third
checks the predicted position along the aisle.
"""

import random as _random


SOURCE = (
    "sum(header + entry * ((advance*x + covered)//pitch)"
    " + trial * ((advance*x + covered)//pitch)"
    " * (((advance*x + covered)//pitch) - 1)"
    " * (((advance*x + covered)//pitch) - 2) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    # Marker trailing edges lie at pitch, twice pitch and so on in mm.
    # A marker counts as soon as the scanner reaches its trailing edge.
    pitch = rng.randrange(600, 1601, 25)
    return {
        "n": n,
        "advance": rng.randint(50, 220),
        "covered": rng.randint(0, 2 * pitch),
        "pitch": pitch,
        "header": rng.choice((24, 32, 48)),
        "entry": rng.choice((12, 16, 20)),
        "trial": rng.choice((8, 12, 16)),
    }


def typed(params):
    # y choices for the origin, y-1 for scale and y-2 for the check
    # give y^3 - 3*y^2 + 2*y trials, including zero for fewer than three.
    t = params["trial"]
    c = (params["header"], 0, params["entry"] + 2*t, 0, 0, -3*t, 0, 0, 0, t)
    return params["n"], params["advance"], params["covered"], params["pitch"], c


def direct(params):
    advance, covered, pitch = params["advance"], params["covered"], params["pitch"]
    header, entry, trial = params["header"], params["entry"], params["trial"]
    total = 0
    for x in range(params["n"]):
        markers = (covered + advance * x) // pitch
        triples = markers * (markers - 1) * (markers - 2)
        total += header + entry * markers + trial * triples
    return total
