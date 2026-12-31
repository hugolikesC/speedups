"""Weekly observation plans for an aquarium network."""

from math import isqrt
from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected n between 1 and 8192")
    rng = Random(seed)
    tank_count = (n + 7) // 8
    habitat_count = (tank_count + 3) // 4
    species_count = isqrt(n)
    water_types = min(4, habitat_count, species_count)

    # Habitat ID, water type and site. Each habitat holds up to four tanks.
    habitats = tuple(
        (1, h, rng.randrange(water_types), h // 5) for h in range(habitat_count)
    )
    tanks = tuple((1, t, t // 4, t % 4) for t in range(tank_count))

    # Cycle through the tanks. Only record removals of animals already present.
    stock = {}
    movements = []
    for i in range(n):
        visit, tank = divmod(i, tank_count)
        habitat = tanks[tank][2]
        water = habitats[habitat][2]
        species = rng.randrange(water, species_count, water_types)
        old = stock.get((tank, species), 0)
        if old:
            delta = rng.choice((-min(2, old), -1, 0, 1, 1, 2))
        else:
            delta = rng.choice((1, 1, 2))
        stock[tank, species] = old + delta
        movements.append((delta, visit, tank, species))

    # A species can require one or two observers on each of its daily rounds.
    max_rounds = min(3, n // species_count)
    rounds = tuple(
        (rng.choice((1, 1, 1, 2)), species, slot, species % water_types)
        for species in range(species_count)
        for slot in rng.sample(range(3), rng.randint(1, max_rounds))
    )

    # Each open day has one assigned team for the habitat.
    max_days = min(7, n // habitat_count)
    days = tuple(
        (1, day, rng.randrange(4), h)
        for h in range(habitat_count)
        for day in rng.sample(range(7), rng.randint(max(1, max_days - 2), max_days))
    )

    tables = (habitats, tanks, tuple(movements), rounds, days)
    edges = ((0, 1, 2), (1, 1, 2), (2, 3, 1), (0, 1, 3))
    return tables, edges, 1
