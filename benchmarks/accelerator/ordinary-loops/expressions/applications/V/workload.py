"""Calculate the total price in cents for a series of poster campaigns.

A shop rents rectangular advertising space by the square centimetre.
The first campaign uses the agreed starting dimensions in centimetres.
For each later campaign the width and height grow by separate fixed amounts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_width = rng.randint(20, 65)
    first_height = rng.randint(30, 90)
    width_step = rng.randint(1, 6)
    height_step = rng.randint(1, 9)
    cents_per_sq_cm = rng.randint(1, 8)
    return n, first_width, first_height, width_step, height_step, cents_per_sq_cm


def total(campaigns, first_width, first_height, width_step, height_step,
          cents_per_sq_cm):
    cost = 0
    width = first_width
    height = first_height
    for _ in range(campaigns):
        cost += width * height * cents_per_sq_cm
        width += width_step
        height += height_step
    return cost


def check(campaigns, first_width, first_height, width_step, height_step,
          cents_per_sq_cm):
    # After i increases, the two added strips scale with i and the new
    # corner shared by the extensions scales with i squared.
    steps = campaigns * (campaigns - 1) // 2
    squares = campaigns * (campaigns - 1) * (2 * campaigns - 1) // 6
    original = campaigns * first_width * first_height
    strips = steps * (first_width * height_step + first_height * width_step)
    corners = squares * width_step * height_step
    return (original + strips + corners) * cents_per_sq_cm
