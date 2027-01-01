"""Sum dispatch quotes in cents to estimate the average cost of a trial batch.

A jam maker has 18 jars ready and tries adding zero or more trays of jars.
Only full crates ship. Each crate after the first raises the handling rate
for every crate in that dispatch. Unpacked jars stay for the next shipment.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    tray_size = rng.randint(3, 8)
    crate_size = rng.choice((10, 12, 15, 16, 18))
    first_cents = rng.randrange(155, 356, 5)
    tier_cents = rng.randint(1, 6)
    return n, tray_size, crate_size, first_cents, tier_cents


def total(trials, tray_size, crate_size, first_cents, tier_cents):
    quotes = 0
    for trays in range(trials):
        crates = (18 + trays * tray_size) // crate_size
        rate = first_cents + (crates - 1) * tier_cents
        quotes += crates * rate
    return quotes


def check(trials, tray_size, crate_size, first_cents, tier_cents):
    if trials == 0:
        return 0
    largest_batch = 18 + (trials - 1) * tray_size
    quotes = 0
    for crate in range(1, largest_batch // crate_size + 1):
        # Count all trials that ship at least this many crates.
        needed = max(0, crate * crate_size - 18)
        first_trial = (needed + tray_size - 1) // tray_size
        # Each previous crate adds one premium to the new crate's rate
        # and pays the same increase on its own rate.
        extra = first_cents + 2 * (crate - 1) * tier_cents
        quotes += (trials - first_trial) * extra
    return quotes
