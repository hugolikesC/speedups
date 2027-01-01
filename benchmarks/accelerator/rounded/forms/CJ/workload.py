"""Rental cost in cents for square floors on widening exhibition stands.

Only complete deck panels fit. Each exposed panel edge takes one trim strip.
Stand widths, increments and panel pitches are measured in millimetres.
"""

import random as _random


SOURCE = (
    "sum(setup + 4*trim*((width + step*x)//pitch) "
    "+ panel*((step*x + width)//pitch)**2 for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "width": 50 * rng.randint(36, 72),
        "step": 25 * rng.randint(4, 9),
        "pitch": 100 * rng.randint(3, 6),
        "setup": 100 * rng.randint(15, 45),
        "trim": 25 * rng.randint(3, 10),
        "panel": 100 * rng.randint(6, 19),
    }


def typed(params):
    # A side of y panels needs 4y trim strips and y squared deck panels.
    c = (params["setup"], 0, 4 * params["trim"], 0, 0, params["panel"], 0, 0, 0, 0)
    return params["n"], params["step"], params["width"], params["pitch"], c


def direct(params):
    width = params["width"]
    total = 0
    for _ in range(params["n"]):
        side = width // params["pitch"]
        total += params["setup"] + (4 * side) * params["trim"] + side**2 * params["panel"]
        width += params["step"]
    return total
