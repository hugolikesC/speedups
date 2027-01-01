"""Budget the caption exports for a text-only broadcast schedule.

The first preview contains the opening notices. Each revision adds one
block of announcements and exports the complete schedule again. The
service bills in cents for processing each bundle and for each reserved
slot left empty. A new preview always starts a fresh bundle.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    opening = rng.randint(6, 18)
    per_block = rng.choice((3, 5, 7, 9, 11))
    slots = rng.choice((8, 12, 16, 20, 24, 32))
    bundle_cents = rng.randint(18, 45)
    empty_cents = rng.randint(1, 3)
    return n, opening, per_block, slots, bundle_cents, empty_cents


def total(n, opening, per_block, slots, bundle_cents, empty_cents):
    cost = 0
    for revision in range(n):
        captions = opening + revision * per_block
        bundles = (captions + slots - 1) // slots
        cost += bundles * bundle_cents + (bundles * slots - captions) * empty_cents
    return cost


def check(n, opening, per_block, slots, bundle_cents, empty_cents):
    # After 'slots' revisions, the added captions fill an exact number
    # of bundles. The sequence of unused positions therefore repeats.
    spare = [(-opening - i * per_block) % slots for i in range(slots)]
    cycles, tail = divmod(n, slots)
    unused = cycles * sum(spare) + sum(spare[:tail])

    captions = n * opening + per_block * n * (n - 1) // 2
    reserved = captions + unused
    return (reserved // slots) * bundle_cents + unused * empty_cents
