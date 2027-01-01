"""Total catering quotes for a festival crew and x additional guests.

The kitchen packs bulk pasta into serving trays and portions it on site.
Any overflow needs another tray. The kitchen quotes full trays, then credits
unused grams in the last tray at the food rate. The packing fee still applies.
Each group size is a separate quote, so spare space cannot carry over.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    portion = rng.randint(145, 285)  # grams per person
    crew_mass = rng.randint(4, 19) * portion
    gross_limit = rng.choice((1800, 2250, 2700))
    capacity = gross_limit - rng.randint(42, 88)  # deduct the empty tray

    # Prices use hundredths of a cent to keep the credit exact.
    food_rate = rng.randint(18, 42)  # per gram
    packing = 100 * rng.randint(35, 85)  # per tray

    # Bias by one gram less than capacity to round up only partial trays.
    b = crew_mass + capacity - 1
    # After the credit, food is charged by actual mass and packing by tray.
    c = (crew_mass * food_rate, portion * food_rate, packing,
         0, 0, 0, 0, 0, 0, 0)
    return n, portion, b, capacity, c


def direct(n, a, b, d, c):
    crew_mass = b - d + 1
    food_rate = c[1] // a
    full_price = d * food_rate + c[2]
    total = 0
    for x in range(n):
        mass = crew_mass + a * x
        trays, partial = divmod(mass, d)
        credit = 0
        if partial:
            trays += 1
            credit = (d - partial) * food_rate
        total += trays * full_price - credit
    return total
