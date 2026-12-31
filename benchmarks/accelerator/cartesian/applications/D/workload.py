"""Conduction through rectangular homes under alternative insulation packages."""

from random import Random


def _house(rng):
    width = rng.randint(65, 120)
    length = width + rng.randint(0, 80)
    height = rng.choice((24, 25, 27, 30, 32))
    gross = 2 * (length + width) * height
    glazing = gross * rng.randint(10, 35) // 100
    return length, width, height, glazing


def _package(rng):
    # Joint specifications for walls, windows, flat roof and ground slab.
    nominal = rng.choice(((1400, 4800, 1050, 850),
                          (450, 2400, 280, 520),
                          (195, 1300, 135, 270)))
    return tuple(value * rng.randint(90, 110) // 100 for value in nominal)


def _interval(rng, climate):
    # Soil tracks the seasonal component more weakly than the air.
    seasonal = rng.randint(-120, 120)
    night = rng.randrange(2)
    outside = climate + seasonal + (30 - 60 * night) + rng.randint(-35, 35)
    ground = climate + seasonal // 3 + rng.randint(-10, 10)
    inside = (220 - 25 * night) + rng.randint(-10, 10)
    hours = rng.choice((4, 6, 8, 12))
    return inside, outside, ground, hours


def _formula():
    length, width, height, glass = (("col", 0, i) for i in range(4))
    wall_u, glass_u, roof_u, slab_u = (("col", 1, i) for i in range(4))
    inside, outside, ground, hours = (("col", 2, i) for i in range(4))

    footprint = ("*", length, width)
    walls = ("-", ("*", ("+", length, width), ("*", 2, height)), glass)
    facade = ("+", ("*", walls, wall_u), ("*", glass, glass_u))
    air = ("*", ("+", facade, ("*", footprint, roof_u)), ("-", inside, outside))
    soil = ("*", ("*", footprint, slab_u), ("-", inside, ground))
    return "*", hours, ("+", air, soil)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")
    rng = Random(seed)
    climate = rng.randint(45, 215)
    houses = tuple(_house(rng) for _ in range(n))
    packages = tuple(_package(rng) for _ in range(n))
    intervals = tuple(_interval(rng, climate) for _ in range(n))
    return (houses, packages, intervals), _formula()
