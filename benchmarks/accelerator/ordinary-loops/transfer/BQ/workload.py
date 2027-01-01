"""Count two-note sound checks across feasible sets of organ pipes.

Each set takes the first one or more pipes from each of two numbered racks.
A technician plays every brass pipe with every wooden pipe once per set.
The test bench has a load limit in grams and needs at least one millimetre
of free space on its mounting rail.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Brass pipes are heavier but use narrower mounts.
    brass_g = rng.randrange(125, 181, 5)
    wood_g = rng.randrange(40, 71, 5)
    brass_mm = rng.randint(16, 24)
    wood_mm = rng.randint(38, 54)

    # Allow the first pair plus a share of the remaining stock on each axis.
    extra_brass = max(0, n - 1)
    extra_wood = max(0, h - 1)
    extra_g = extra_brass * brass_g + extra_wood * wood_g
    extra_mm = extra_brass * brass_mm + extra_wood * wood_mm
    load_g = brass_g + wood_g + extra_g * rng.randint(51, 60) // 100
    rail_mm = brass_mm + wood_mm + 1 + extra_mm * rng.randint(51, 60) // 100
    return (n, h, brass_g, wood_g, brass_mm, wood_mm,
            min(load_g, 10**15), min(rail_mm, 10**15))


def total(brass_count, wood_count, brass_g, wood_g, brass_mm, wood_mm, load_g, rail_mm):
    pairings = 0
    for more_brass in range(brass_count):
        for more_wood in range(wood_count):
            if (
                (more_brass + 1) * brass_g + (more_wood + 1) * wood_g <= load_g
                and (more_brass + 1) * brass_mm + (more_wood + 1) * wood_mm < rail_mm
            ):
                pairings += (more_brass + 1) * (more_wood + 1)
    return pairings


def check(brass_count, wood_count, brass_g, wood_g, brass_mm, wood_mm, load_g, rail_mm):
    pairings = 0
    for wood in range(1, wood_count + 1):
        by_load = (load_g - wood * wood_g) // brass_g
        by_space = (rail_mm - 1 - wood * wood_mm) // brass_mm
        limit = max(0, min(brass_count, by_load, by_space))
        # For this rack of wooden pipes, sum the brass counts from 1 to limit.
        pairings += wood * limit * (limit + 1) // 2
    return pairings
