"""Shipping quote scenarios for a parcel catalogue and a set of van routes."""

from random import Random


def _package(rng):
    kg = min(rng.randint(1, 25), rng.randint(1, 25))
    blocks = kg // 3 + rng.randint(1, 4)
    handling = 80 + 4 * kg + 6 * blocks + rng.choice((0, 0, 0, 45))
    credit = rng.choice((0, 0, handling // 10, handling // 5))
    return kg, blocks, handling, credit


def _route(rng):
    city = rng.randint(2, 35)
    highway = rng.choice((0, rng.randint(25, 95), rng.randint(100, 420)))
    dispatch = 190 + 7 * city + rng.choice((0, 25, 55))
    # Longer highway legs qualify for lower base rates per load point and km.
    rate = (45 if highway >= 100 else 65 if highway else 90) + rng.randint(-4, 4)
    return city, highway, dispatch, rate


def _fuel(rng):
    reference = rng.randint(125, 195)
    pump = reference + rng.randint(-30, 45)
    highway_ml = rng.randint(75, 125)
    city_ml = highway_ml + rng.randint(25, 65)
    return pump, reference, city_ml, highway_ml


def _formula():
    kg, blocks, handling, credit = (("col", 0, k) for k in range(4))
    city, highway, dispatch, rate = (("col", 1, k) for k in range(4))
    pump, reference, city_ml, highway_ml = (("col", 2, k) for k in range(4))

    # Express the quote in millionths of a cent. A van carries 1,000 points.
    points = ("+", kg, blocks)
    fixed = ("*", 1_000_000, ("+", ("-", handling, credit), dispatch))
    transport = ("*", ("+", city, highway), ("*", 1000, rate))
    volume_ml = ("+", ("*", city, city_ml), ("*", highway, highway_ml))
    adjustment = ("*", ("-", pump, reference), volume_ml)
    return ("+", fixed, ("*", points, ("+", transport, adjustment)))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected n between 1 and 8192")
    rng = Random(seed)
    tables = (
        tuple(_package(rng) for _ in range(n)),
        tuple(_route(rng) for _ in range((n + 3) // 4)),
        tuple(_fuel(rng) for _ in range((n + 15) // 16)),
    )
    return tables, _formula()
