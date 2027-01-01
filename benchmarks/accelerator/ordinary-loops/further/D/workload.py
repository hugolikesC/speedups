"""Quote a facade repaint in cents, working from the top floor down to floor one.

Each floor has the same wall area in square metres. The painter charges a
higher rate above the boom lift's reach, where a suspended platform is
needed. Hoisting paint from the ground costs extra per pail per floor.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    lift_reach = min(n, max(1, (n * rng.randint(35, 65) + 50) // 100))
    wall_area = rng.randint(12, 72)
    # Each floor gets full pails, with 18 square metres of coverage per pail.
    pails = (wall_area + 17) // 18
    lift_rate = rng.randint(14, 26) * 100
    platform_rate = lift_rate + rng.randint(6, 18) * 100
    hoist_rate = rng.randint(15, 65)
    return n, lift_reach, wall_area, pails, lift_rate, platform_rate, hoist_rate


def total(top_floor, lift_reach, wall_area, pails, lift_rate, platform_rate, hoist_rate):
    cents = 0
    for level in range(top_floor, 0, -1):
        if level > lift_reach:
            cents += wall_area * platform_rate + level * pails * hoist_rate
        else:
            cents += wall_area * lift_rate + level * pails * hoist_rate
    return cents


def check(top_floor, lift_reach, wall_area, pails, lift_rate, platform_rate, hoist_rate):
    lower = min(top_floor, max(0, lift_reach))
    upper = top_floor - lower
    painting = wall_area * (lower * lift_rate + upper * platform_rate)
    # The first storey is crossed by every pail, the last by one floor's supply.
    travel = pails * top_floor * (top_floor + 1) // 2
    return painting + travel * hoist_rate
