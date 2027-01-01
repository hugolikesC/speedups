"""Budget for protective sleeves for a series of growing album orders.

The archive store needs one sleeve per album. Each order gets whole packs
with its own destination label on every pack. Spare sleeves stay with that
order. Both the pack price and the label charge are in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_albums = rng.randint(8, 130)
    growth = rng.randint(1, 17)
    pack_size = rng.choice((20, 25, 40, 50, 100))
    pack_cents = pack_size * rng.randint(9, 22)
    label_cents = rng.randint(5, 35)
    return n, first_albums, growth, pack_size, pack_cents, label_cents


def total(orders, first_albums, growth, pack_size, pack_cents, label_cents):
    cents = 0
    for order in range(orders):
        albums = first_albums + order * growth
        packs = (albums + pack_size - 1) // pack_size
        cents += packs * (pack_cents + label_cents)
    return cents


def check(orders, first_albums, growth, pack_size, pack_cents, label_cents):
    if orders == 0:
        return 0
    largest_order = first_albums + (orders - 1) * growth
    purchased = 0
    # Count the orders needing each successive pack. The next pack is
    # necessary only once the album count exceeds the capacity so far.
    for covered in range(0, largest_order, pack_size):
        first_needed = max(0, (covered - first_albums) // growth + 1)
        purchased += orders - first_needed
    return purchased * pack_cents + purchased * label_cents
