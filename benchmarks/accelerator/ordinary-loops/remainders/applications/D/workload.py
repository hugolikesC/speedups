"""Count unused slots passing the loading station of a rotating bin rack.

Each slot holds one bin. The rack finishes a full turn before switching
batches, leaving any unfilled slots on the last turn empty. Each successive
batch has one more tray of bins than the previous batch.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    slots = rng.choice((8, 10, 12, 16, 18, 20, 24))
    tray_size = rng.randint(1, 6)
    first_batch = rng.randint(1, 4) * tray_size
    return n, first_batch, tray_size, slots


def total(n, first_batch, tray_size, slots):
    unused = 0
    for i in range(n):
        unused += (-tray_size * i - first_batch) % slots
    return unused


def check(n, first_batch, tray_size, slots):
    bins = first_batch
    capacity = 0
    loaded = 0
    for _ in range(n):
        turns = (bins + slots - 1) // slots
        capacity += turns * slots
        loaded += bins
        bins += tray_size
    return capacity - loaded
