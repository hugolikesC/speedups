"""Price envelope orders at a pharmacy's stationery counter in cents.

The counter quotes one order of each size starting at a dozen envelopes.
Each order includes whole packs of blank envelopes. The counter prints a
design on the requested quantity and includes any spare envelopes unprinted.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    per_pack = rng.choice((8, 10, 12, 20, 25, 50))
    pack_cents = per_pack * rng.randint(4, 12) + rng.randint(0, 15)
    print_cents = rng.randint(2, 10)
    return 12 + n, per_pack, pack_cents, print_cents


def total(stop, per_pack, pack_cents, print_cents):
    cost = 0
    for envelopes in range(12, stop):
        packs = (envelopes + per_pack - 1) // per_pack
        cost += packs * pack_cents + envelopes * print_cents
    return cost


def check(stop, per_pack, pack_cents, print_cents):
    # From size one up, each complete block of order sizes needs the
    # same number of packs. Subtract the sizes below the minimum order.
    packs = 0
    for largest, sign in ((stop - 1, 1), (11, -1)):
        blocks, extra = divmod(largest, per_pack)
        full_blocks = per_pack * blocks * (blocks + 1) // 2
        packs += sign * (full_blocks + extra * (blocks + 1))

    printed = (stop - 12) * (12 + stop - 1) // 2
    return packs * pack_cents + printed * print_cents
