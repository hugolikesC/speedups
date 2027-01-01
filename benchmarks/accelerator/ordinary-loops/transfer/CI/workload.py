"""Add survey points across a fishery's eligible stocking plans.

The fishery has already committed to some perch and bream. Each perch
costs two credits and each bream costs three. To compare order ranges,
the fishery totals the points for all combinations that meet its minimum
fish count and stay within its budget. Survey weights are points per fish.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_perch = rng.randint(8, 45)
    first_bream = rng.randint(5, 32)
    extra_perch = max(0, n - 1)
    extra_bream = max(0, h - 1)
    extra_fish = extra_perch + extra_bream
    extra_cost = 2 * extra_perch + 3 * extra_bream
    minimum = first_perch + first_bream + (rng.randint(28, 38) * extra_fish + 50) // 100
    budget = 2 * first_perch + 3 * first_bream + rng.randint(60, 74) * extra_cost // 100
    perch_points, bream_points = rng.sample(range(2, 12), 2)
    return (
        first_perch, first_perch + n, first_bream, first_bream + h,
        minimum, budget, perch_points, bream_points,
    )


def total(first_perch, perch_stop, first_bream, bream_stop,
          minimum, budget, perch_points, bream_points):
    score = 0
    for perch in range(first_perch, perch_stop):
        for bream in range(first_bream, bream_stop):
            if perch + bream >= minimum and 2 * perch + 3 * bream <= budget:
                score += perch_points * perch + bream_points * bream
    return score


def check(first_perch, perch_stop, first_bream, bream_stop,
          minimum, budget, perch_points, bream_points):
    # With bream fixed, the count sets a floor and the budget sets a
    # ceiling on perch. Sum the consecutive counts between these limits.
    perch_count = 0
    bream_count = 0
    for bream in range(first_bream, bream_stop):
        least = max(first_perch, minimum - bream)
        most = min(perch_stop - 1, (budget - 3 * bream) // 2)
        if least <= most:
            choices = most - least + 1
            perch_count += choices * (least + most) // 2
            bream_count += choices * bream
    return perch_count * perch_points + bream_count * bream_points
