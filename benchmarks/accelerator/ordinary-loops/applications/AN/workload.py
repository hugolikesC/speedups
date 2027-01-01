"""Sum batch revenues in cents for a bakery's average order estimate.

The order form offers quantities starting at zero for tin and hearth loaves.
A tin loaf needs more flour in grams. A wide hearth loaf occupies two oven
slots while it bakes. Count oven time in slot-minutes and include each
quantity pair once if the bakery has enough of both resources.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    tin_minutes = rng.randint(35, 42)
    hearth_minutes = 2 * rng.randint(25, 33)
    tin_grams = rng.randrange(465, 561, 5)
    hearth_grams = rng.randrange(305, 371, 5)

    # Stock for a planned mix with less than one extra loaf of slack.
    planned_tins = (max(n - 1, 0) * rng.randint(43, 57) + 50) // 100
    planned_hearths = (max(h - 1, 0) * rng.randint(43, 57) + 50) // 100
    oven = planned_tins * tin_minutes + planned_hearths * hearth_minutes
    flour = planned_tins * tin_grams + planned_hearths * hearth_grams
    oven = min(10**15, oven + rng.randrange(tin_minutes))
    flour = min(10**15, flour + rng.randrange(hearth_grams))
    tin_cents = rng.randrange(425, 576, 5)
    hearth_cents = rng.randrange(375, 526, 5)
    return (n, h, tin_minutes, hearth_minutes, oven, tin_grams, hearth_grams,
            flour, tin_cents, hearth_cents)


def total(tin_options, hearth_options, tin_minutes, hearth_minutes, oven,
          tin_grams, hearth_grams, flour, tin_cents, hearth_cents):
    revenue = 0
    for tins in range(tin_options):
        for hearths in range(hearth_options):
            if (tins * tin_minutes + hearths * hearth_minutes <= oven
                    and tins * tin_grams + hearths * hearth_grams <= flour):
                revenue += tins * tin_cents + hearths * hearth_cents
    return revenue


def check(tin_options, hearth_options, tin_minutes, hearth_minutes, oven,
          tin_grams, hearth_grams, flour, tin_cents, hearth_cents):
    revenue = 0
    for hearths in range(hearth_options):
        by_time = (oven - hearths * hearth_minutes) // tin_minutes
        by_flour = (flour - hearths * hearth_grams) // tin_grams
        most_tins = min(tin_options - 1, by_time, by_flour)
        if most_tins < 0:
            break
        # The feasible tin quantities run from zero through most_tins.
        batches = most_tins + 1
        revenue += batches * hearths * hearth_cents
        revenue += most_tins * batches // 2 * tin_cents
    return revenue
