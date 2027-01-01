"""Budget for packing one of each feasible map order, in millionths of a dollar.

One wall map uses as much paper as four pocket maps. Pocket maps take
longer to fold and band than flat maps take to sleeve. For each wall map
under a stack of folded maps, a trial tariff adds a crease allowance
proportional to the square of the stack height in pocket maps.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    fold_seconds = rng.randint(18, 26)
    bag_seconds = rng.randint(4, 6)

    # Start with supplies for a mixed order and a little spare capacity.
    pockets = n * rng.randint(38, 55) // 100
    walls = h * rng.randint(38, 55) // 100
    paper = pockets + 4 * walls + rng.randrange(2)
    seconds = pockets * fold_seconds + walls * bag_seconds + rng.randrange(bag_seconds)

    band_cost = rng.randint(5, 12) * 10_000
    sleeve_cost = rng.randint(18, 38) * 10_000
    crease_rate = rng.randint(1, 3)
    return (
        n, h, min(paper, 10**15), min(seconds, 10**15),
        fold_seconds, bag_seconds, band_cost, sleeve_cost, crease_rate,
    )


def total(
    pocket_choices, wall_choices, paper, seconds, fold_seconds, bag_seconds,
    band_cost, sleeve_cost, crease_rate,
):
    cost = 0
    for pockets in range(pocket_choices):
        for walls in range(wall_choices):
            if (
                pockets + 4 * walls <= paper
                and pockets * fold_seconds + walls * bag_seconds <= seconds
            ):
                cost += pockets * band_cost + walls * (
                    sleeve_cost + crease_rate * pockets**2
                )
    return cost


def check(
    pocket_choices, wall_choices, paper, seconds, fold_seconds, bag_seconds,
    band_cost, sleeve_cost, crease_rate,
):
    # Fix the flat stack. Every pocket count from zero to the smaller
    # resource limit fits, so sum the linear and quadratic parts separately.
    cost = 0
    for walls in range(wall_choices):
        last = min(
            pocket_choices - 1,
            paper - 4 * walls,
            (seconds - bag_seconds * walls) // fold_seconds,
        )
        if last < 0:
            break
        orders = last + 1
        pocket_count = last * orders // 2
        squared_counts = last * orders * (2 * last + 1) // 6
        cost += sleeve_cost * walls * orders
        cost += band_cost * pocket_count
        cost += crease_rate * walls * squared_counts
    return cost
