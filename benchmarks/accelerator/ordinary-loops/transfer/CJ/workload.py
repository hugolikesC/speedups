"""Budget packaging and wasted fabric in cents for custom curtain orders.

Each order adds one pair of panels and uses a different print, so leftover
fabric cannot pass to the next order. A panel needs one continuous cut.
Rolls have a fixed length in centimetres, and each pair gets one wrapper.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_pairs = rng.randint(1, 12)
    roll_cm = rng.choice((2000, 2500, 3000, 4000, 5000))
    panel_cm = rng.randrange(120, 271, 5)
    panels_per_roll = roll_cm // panel_cm
    wrap_cents = rng.randint(35, 180)
    cents_per_cm = rng.randint(4, 18)
    return n, first_pairs, roll_cm, panel_cm, panels_per_roll, wrap_cents, cents_per_cm


def total(orders, first_pairs, roll_cm, panel_cm, panels_per_roll, wrap_cents, cents_per_cm):
    cost = 0
    for order in range(orders):
        pairs = first_pairs + order
        rolls = (2 * pairs + panels_per_roll - 1) // panels_per_roll
        cost += pairs * wrap_cents + (rolls * roll_cm - 2 * pairs * panel_cm) * cents_per_cm
    return cost


def check(orders, first_pairs, roll_cm, panel_cm, panels_per_roll, wrap_cents, cents_per_cm):
    pair_count = orders * (2 * first_pairs + orders - 1) // 2
    # A fully cut roll can still leave a strip too short for another panel.
    strip_cm = roll_cm - panels_per_roll * panel_cm
    waste_cm = 0
    for pairs in range(first_pairs, first_pairs + orders):
        full_rolls, last_panels = divmod(2 * pairs, panels_per_roll)
        waste_cm += full_rolls * strip_cm
        if last_panels:
            waste_cm += roll_cm - last_panels * panel_cm
    return pair_count * wrap_cents + waste_cm * cents_per_cm
