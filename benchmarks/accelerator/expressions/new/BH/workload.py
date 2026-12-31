"""Pairwise yield and contribution review for electric coffee roasting lines."""

from random import Random


def _reading(rng):
    # Same ten-kilogram charge and recipe. Damp lots tend to lose more
    # weight and take more energy. Scales report in five-gram increments.
    moisture = rng.randrange(95, 126)
    development = rng.randrange(-12, 13)
    grams = 8500 - 5 * (moisture - 110 + development)
    wh = 3500 + 20 * (moisture - 110) + 10 * (development + rng.randrange(-20, 21))
    return grams, wh, moisture


def _current(rng, n):
    lines = min(4, (n + 19) // 20)
    offsets = tuple((5 * rng.randrange(-12, 13), 10 * rng.randrange(-30, 31))
                    for _ in range(lines))
    for i in range(n):
        line = rng.randrange(lines)
        mass_offset, energy_offset = offsets[line]
        grams, wh, _ = _reading(rng)
        yield line, i // 24, grams + mass_offset, wh + energy_offset


def _prices(rng, week):
    # Cents per kilogram for sales and packing, cents per kWh for power.
    pack_size = rng.choice((250, 500, 1000))
    bags_per_kg = 1000 // pack_size
    sale = rng.randrange(1450, 1901) + 90 * bags_per_kg
    packing = bags_per_kg * rng.randrange(38, 65)
    return week, sale, packing, rng.randrange(12, 38)


def _shortfall():
    mass, energy = ("col", 0, 2), ("col", 0, 3)
    ref_mass, ref_energy = ("col", 1, 1), ("col", 1, 2)
    sale, packing, power = (("col", 2, i) for i in (1, 2, 3))
    missed_margin = ("*", ("-", ref_mass, mass), ("-", sale, packing))
    extra_power = ("*", ("-", energy, ref_energy), power)
    return "+", missed_margin, extra_power


def generate(seed, n):
    """Compare current batches with a common historical reference population."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 batches")
    rng = Random(seed)
    batches = tuple(_current(rng, n))
    references = tuple((i, *_reading(rng)) for i in range((n + 1) // 2))
    rates = tuple(_prices(rng, i) for i in range((n + 23) // 24))
    edges = ((0, 2, "<", 1), (0, 1, "==", 0))
    return (batches, references, rates), edges, 0, _shortfall()
