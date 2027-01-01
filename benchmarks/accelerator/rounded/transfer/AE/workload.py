"""Delivery charges in cents for concrete edging on a widening row of plots.

Each successive frontage is longer and one haul segment farther from the yard.
The carrier delivers complete pallet layers only. The installer finishes each
short remainder with loose blocks already on site.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    block_mm = rng.choice((300, 400, 450, 500, 600))
    per_layer = rng.choice((6, 8, 10, 12))
    d = block_mm * per_layer
    a = rng.randrange(175, 951, 25)  # Extra frontage per plot in millimetres
    b = rng.randint(1, 4) * d + rng.randrange(0, d, 25)

    # Each segment adds a vehicle charge and a load charge per full layer.
    dispatch = 100 * rng.randint(20, 65)
    vehicle_step = rng.randint(5, 16)
    handling = rng.randrange(85, 261, 5)
    load_step = rng.randint(1, 4)
    c = (dispatch, vehicle_step, handling, 0, load_step, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    frontage = b
    vehicle = c[0]
    layer_rate = c[2]
    cents = 0
    for _ in range(n):
        layers = frontage // d
        cents += vehicle + layers * layer_rate
        frontage += a
        vehicle += c[1]
        layer_rate += c[4]
    return cents
