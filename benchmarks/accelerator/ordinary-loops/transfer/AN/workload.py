"""Compare breakfast tray batches by the cost of unused portions.

The hotel offers a tour group a choice of attendance levels, starting
with the confirmed guests and adding one more party at each level.
The kitchen prepares full batches of buffet trays. Each guest takes
one portion. Sum the kitchen's waste charge in cents across the offers.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    confirmed = rng.randint(18, 120)
    party_size = rng.randint(1, 6)
    portions_per_tray = rng.choice((6, 8, 10, 12))
    trays_per_batch = rng.choice((2, 3, 4))
    batch_size = portions_per_tray * trays_per_batch
    cents_per_portion = rng.randrange(95, 401, 5)
    return n, confirmed, party_size, batch_size, cents_per_portion


def total(n, confirmed, party_size, batch_size, cents_per_portion):
    charge = 0
    for i in range(n):
        guests = confirmed + party_size * i
        batches = (guests + batch_size - 1) // batch_size
        charge += (batches * batch_size - guests) * cents_per_portion
    return charge


def check(n, confirmed, party_size, batch_size, cents_per_portion):
    # After batch_size extra parties, demand has grown by exactly
    # party_size full batches, so the sequence of leftovers repeats.
    repeats, tail = divmod(n, batch_size)
    unused = (-confirmed) % batch_size
    portions = 0
    for position in range(min(n, batch_size)):
        copies = repeats
        if position < tail:
            copies += 1
        portions += copies * unused
        unused = (unused - party_size) % batch_size
    return portions * cents_per_portion
