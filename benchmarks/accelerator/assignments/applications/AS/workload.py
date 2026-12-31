"""Stage plan coordinates of two lamps on a translating turntable."""

from random import Random


NAMES = ("hub_x", "hub_y", "travel", "spot_x", "spot_y", "wash_x", "wash_y")

SOURCE = """spot_x, spot_y = hub_x + travel - (spot_y - hub_y), hub_y + (spot_x - hub_x)
wash_x, wash_y = hub_x + travel - (wash_y - hub_y), hub_y + (wash_x - hub_x)
hub_x += travel"""


def generate(seed):
    """Lay out the hub and two independent mounting points in millimetres."""
    rng = Random(seed)
    hub_x = 25 * rng.randint(-300, 300)
    hub_y = 25 * rng.randint(40, 560)
    travel = 25 * rng.randint(-12, 12)
    spot_x = hub_x + 25 * rng.randint(16, 48)
    spot_y = hub_y + 25 * rng.randint(-8, 8)
    wash_x = hub_x - 25 * rng.randint(12, 40)
    wash_y = hub_y + 25 * rng.randint(-12, 12)
    return hub_x, hub_y, travel, spot_x, spot_y, wash_x, wash_y


def direct(state, ticks):
    hub_x, hub_y, travel, spot_x, spot_y, wash_x, wash_y = state
    for _ in range(ticks):
        spot_x, spot_y = hub_x + travel - (spot_y - hub_y), hub_y + (spot_x - hub_x)
        wash_x, wash_y = hub_x + travel - (wash_y - hub_y), hub_y + (wash_x - hub_x)
        hub_x += travel
    return hub_x, hub_y, travel, spot_x, spot_y, wash_x, wash_y
