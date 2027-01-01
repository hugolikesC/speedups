"""Overnight storage fees for a pair of packaging machines.

A shipment needs one batch of cups and one of lids. Each machine counts
sleeves. At closing, a batch of cups still waiting for lids needs a staging
bay. The warehouse charges a flat fee in cents for each night the bay is used.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # A lid sleeve holds twice as many pieces as a cup sleeve. Both
    # machines pack the same number of pieces per day, in fifths of a batch.
    lid_batch = rng.choice((50, 60, 75, 100, 120))
    cup_batch = 2 * lid_batch
    lids_daily = rng.randint(1, 6) * lid_batch + rng.randint(1, 4) * (lid_batch // 5)
    cups_daily = 2 * lids_daily

    # Both start partway through a batch. Cups lead by 40 to 60 percent
    # of a batch. Day zero records the first closing counts in sleeves.
    lid_start = rng.randrange(lid_batch // 3)
    cup_start = 2 * lid_start + rng.randint(2 * cup_batch // 5, 3 * cup_batch // 5)
    first_cups = cup_start + cups_daily
    first_lids = lid_start + lids_daily
    bay_cents = 25 * rng.randint(12, 48)
    return n, first_cups, cups_daily, cup_batch, first_lids, lids_daily, lid_batch, bay_cents


def total(days, first_cups, cups_daily, cup_batch, first_lids, lids_daily, lid_batch, bay_cents):
    cost = 0
    for day in range(days):
        cup_batches = (cups_daily * day + first_cups) // cup_batch
        if cup_batches > (lids_daily * day + first_lids) // lid_batch:
            cost += bay_cents
    return cost


def check(days, first_cups, cups_daily, cup_batch, first_lids, lids_daily, lid_batch, bay_cents):
    # Carry leftover sleeves and the balance of completed batches.
    cups, lids = first_cups, first_lids
    waiting = nights = 0
    for _ in range(days):
        new_cup_batches, cups = divmod(cups, cup_batch)
        new_lid_batches, lids = divmod(lids, lid_batch)
        waiting += new_cup_batches - new_lid_batches
        if waiting > 0:
            nights += 1
        cups += cups_daily
        lids += lids_daily
    return nights * bay_cents
