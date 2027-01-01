"""Total packing volume in cubic millimetres for a family of open trays.

Larger blanks call for deeper walls. The cutter rounds the target depth
down to whole millimetres, removes that size of square from each corner
and folds up the sides. Ignore board thickness and fold allowances.
"""

import random as _random


SOURCE = (
    "sum((length + longstep*x - 2*((rise*x + start)//pitch)) * "
    "(width + widestep*x - 2*((rise*x + start)//pitch)) * "
    "((rise*x + start)//pitch) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    # Blanks grow at least 1 mm per side dimension. The two opposing
    # walls together require at most 0.85 mm of extra stock per design.
    return dict(n=n, length=rng.randint(320, 640), width=rng.randint(160, 300),
                longstep=rng.randint(1, 3), widestep=rng.randint(1, 2),
                start=rng.randint(12000, 48000), rise=rng.randint(125, 425),
                pitch=1000)  # target depths in micrometres


def typed(params):
    length, width = params["length"], params["width"]
    u, v = params["longstep"], params["widestep"]
    # Expand y*(length + u*x - 2*y)*(width + v*x - 2*y).
    c = (0, 0, length * width, 0, length * v + width * u,
         -2 * (length + width), 0, u * v, -2 * (u + v), 4)
    return params["n"], params["rise"], params["start"], params["pitch"], c


def direct(params):
    length, width = params["length"], params["width"]
    u, v = params["longstep"], params["widestep"]
    rise, start, pitch = params["rise"], params["start"], params["pitch"]
    volume = 0
    for x in range(params["n"]):
        height = (start + x * rise) // pitch
        base_length = length + u * x - 2 * height
        base_width = width + v * x - 2 * height
        volume += base_length * base_width * height
    return volume
