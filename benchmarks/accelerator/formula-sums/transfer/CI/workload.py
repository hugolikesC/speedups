"""Price a trading game's delivery quests in whole coins.

Quest x ships x+1 crates. The airship charges a base rate per crate
plus a penalty per crate proportional to the squared deviation from its
ideal load. The courier quotes a flat rate per crate. Sum the cheaper
shipping bill for each quest to set the coin budget for the full series.
"""

from random import Random


SOURCE = (
    "sum(((x + 1) * (base + (penalty * (((x + 1) - ideal)**2)))) "
    "if ((base + (penalty * (((x + 1) - ideal)**2))) <= courier) "
    "else ((x + 1) * courier) for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    # Standard orders go up to sixteen stacks of 64 crates. Larger
    # bonus quests keep the rates set for that standard range.
    stock = min(n, 16 * 64)
    shift = stock // 16
    ideal = stock // 2 + 1 + rng.randint(-shift, shift)
    # Pick a range of loads around the ideal where the airship wins
    # or ties. The courier premium falls strictly below the penalty
    # one crate beyond that range, so both quotes matter from n=2 on.
    radius = rng.randint(stock // 5, stock // 4)
    penalty = rng.randint(1, 2) if radius else 2
    # Scale the base with the surcharge at the edge of the range.
    # With radius <= 256 and ideal <= 577, even the expanded cubic
    # has all coefficient magnitudes below 740,000.
    base = radius * radius + rng.randint(12, 50)
    margin = rng.randint(0, 2 * radius) if radius else 1
    courier = base + penalty * radius * radius + margin
    return SOURCE, {
        "n": n,
        "ideal": ideal,
        "penalty": penalty,
        "base": base,
        "courier": courier,
    }


def direct(params):
    n, ideal = params["n"], params["ideal"]
    base, penalty = params["base"], params["penalty"]
    courier = params["courier"]
    total = 0
    for x in range(n):
        crates = x + 1
        delta = crates - ideal
        airship = base + penalty * delta * delta
        total += crates * (airship if airship <= courier else courier)
    return total
