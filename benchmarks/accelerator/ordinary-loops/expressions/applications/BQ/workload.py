"""Total the purchase prices of all feasible spare parts kits, in cents.

A mobile workshop compares kits of dense bearings and bulky filters.
Each count starts at zero and stops before its supplied upper bound.
The case has a weight allowance in grams and a space allowance in cubic
centimetres. Each feasible pair contributes its price once to the sum
used to calculate the average kit price.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    bearing_g = rng.randint(180, 320)
    filter_g = rng.randint(50, 110)
    bearing_cm3 = rng.randint(35, 75)
    filter_cm3 = rng.randint(200, 340)
    bearing_cents = rng.randint(450, 1250)
    filter_cents = rng.randint(220, 780)

    # Size the case for a typical mixed kit with a little spare capacity.
    bearings = (max(0, n - 1) * rng.randint(35, 60) + 50) // 100
    filters = (max(0, h - 1) * rng.randint(35, 60) + 50) // 100
    max_g = bearings * bearing_g + filters * filter_g + rng.randrange(filter_g)
    max_cm3 = bearings * bearing_cm3 + filters * filter_cm3 + rng.randrange(bearing_cm3)
    return (
        n, h, bearing_g, filter_g, bearing_cm3, filter_cm3,
        max_g, max_cm3, bearing_cents, filter_cents,
    )


def total(
    bearing_counts, filter_counts, bearing_g, filter_g, bearing_cm3, filter_cm3,
    max_g, max_cm3, bearing_cents, filter_cents,
):
    return sum(
        bearings * bearing_cents + filters * filter_cents
        for bearings in range(bearing_counts)
        for filters in range(filter_counts)
        if bearings * bearing_g + filters * filter_g <= max_g
        and bearings * bearing_cm3 + filters * filter_cm3 <= max_cm3
    )


def check(
    bearing_counts, filter_counts, bearing_g, filter_g, bearing_cm3, filter_cm3,
    max_g, max_cm3, bearing_cents, filter_cents,
):
    # For each filter count the feasible bearing counts form a prefix.
    # Add the filter cost once per kit and sum the bearing counts in bulk.
    cents = 0
    for filters in range(filter_counts):
        grams_left = max_g - filters * filter_g
        space_left = max_cm3 - filters * filter_cm3
        if grams_left < 0 or space_left < 0:
            break
        choices = min(
            bearing_counts,
            1 + grams_left // bearing_g,
            1 + space_left // bearing_cm3,
        )
        cents += choices * filters * filter_cents
        cents += choices * (choices - 1) // 2 * bearing_cents
    return cents
