"""Estimate loose soil delivery mass for a collection of raised beds."""

from random import Random


def _beds(rng, n):
    renewal_rate = rng.randrange(2, 9)
    for _ in range(n):
        width = rng.choice((60, 80, 90, 100, 120))
        length = width * rng.choice((1, 2, 2, 3))
        depth = rng.choice((20, 25, 30, 35, 40, 45))
        # A renovation retains most of the old fill. New beds start empty.
        retained = depth - rng.randrange(3, 16) if rng.randrange(10) < renewal_rate else 0
        yield length, width, depth, retained


def _batches(rng, n):
    for _ in range(n):
        compost = rng.randrange(3, 8)
        bark = rng.randrange(1, 5)
        grit = rng.randrange(1, 5)
        # Of twenty scoops the remainder is topsoil. More organic material
        # tends to require more loose litres per fifty settled litres.
        extra = compost + bark + rng.randrange(-3, 2)
        yield compost, bark, grit, extra


def _bin_samples(rng, n):
    wetness = rng.randrange(11)
    for _ in range(n):
        # A common weather history influences all four one-litre samples.
        wetness = min(10, max(0, wetness + rng.randrange(-2, 3)))
        yield (
            1050 + 30 * wetness + rng.randrange(-90, 91),
            400 + 26 * wetness + rng.randrange(-50, 51),
            180 + 18 * wetness + rng.randrange(-30, 31),
            1430 + 12 * wetness + rng.randrange(-100, 101),
        )


def generate(seed, n):
    """Return bed dimensions, batch logs, measured densities and a mass formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected an integer n from 1 through 8192")
    seeds = Random(seed)
    beds = tuple(_beds(Random(seeds.getrandbits(64)), n))
    batches = tuple(_batches(Random(seeds.getrandbits(64)), (n + 3) // 4))
    samples = tuple(_bin_samples(Random(seeds.getrandbits(64)), (n + 7) // 8))

    length, width, depth, retained = (("col", 0, k) for k in range(4))
    compost, bark, grit, extra = (("col", 1, k) for k in range(4))
    soil_g, compost_g, bark_g, grit_g = (("col", 2, k) for k in range(4))
    volume = ("*", ("*", length, width), ("-", depth, retained))
    soil = ("-", 20, ("+", compost, ("+", bark, grit)))
    blend = (
        "+",
        ("+", ("*", soil, soil_g), ("*", compost, compost_g)),
        ("+", ("*", bark, bark_g), ("*", grit, grit_g)),
    )
    # The factors 1000 cubic centimetres per litre, 20 scoops and 50 litres
    # multiply to a million. The integer result therefore uses micrograms.
    expr = ("*", volume, ("*", ("+", 50, extra), blend))
    return (beds, batches, samples), expr
