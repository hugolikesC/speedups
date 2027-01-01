"""Sum packing quotes in cents for possible pickup times one minute apart.

Washer and dryer lines finish equal batches on the same cycle. The dryer
line starts slightly earlier, so it can be one batch ahead. Each matched
set gets a joint packing rate. Spare dryers need individual packing.
Dividing the sum by the number of possible pickups gives the mean quote
when each pickup time is equally likely.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle = rng.randint(240, 480)
    # Seconds already worked by each line at the first possible pickup.
    washer_secs = cycle + rng.randrange(cycle)
    dryer_secs = washer_secs + rng.randint((cycle + 3) // 4, cycle // 3)
    batch = rng.randint(2, 6)
    single_cents = rng.randrange(900, 1601, 25)
    pair_cents = 2 * single_cents - rng.randrange(200, 501, 25)
    return n, cycle, washer_secs, dryer_secs, batch, pair_cents, single_cents


def total(minutes, cycle, washer_secs, dryer_secs, batch, pair_cents, single_cents):
    cost = 0
    for minute in range(minutes):
        if (60 * minute + washer_secs) // cycle == (60 * minute + dryer_secs) // cycle:
            cost += batch * pair_cents * ((60 * minute + washer_secs) // cycle)
        else:
            cost += batch * (
                pair_cents * ((60 * minute + washer_secs) // cycle) + single_cents
            )
    return cost


def check(minutes, cycle, washer_secs, dryer_secs, batch, pair_cents, single_cents):
    # Replay batch completions, including those before the first pickup.
    next_washer = cycle - washer_secs
    next_dryer = cycle - dryer_secs
    washers = dryers = 0
    sets = loose = 0
    for second in range(0, 60 * minutes, 60):
        while next_washer <= second:
            washers += batch
            next_washer += cycle
        while next_dryer <= second:
            dryers += batch
            next_dryer += cycle
        sets += min(washers, dryers)
        loose += abs(dryers - washers)
    return sets * pair_cents + loose * single_cents
