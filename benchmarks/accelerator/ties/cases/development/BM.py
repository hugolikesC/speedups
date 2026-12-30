import random


TITLE = "Nursery pot inventory by aisle and available stock"
DESCRIPTION = (
    "A nursery exports bins of empty pots in descending aisle order and lists "
    "them by ascending aisle, with the lowest available stock first after "
    "subtracting reservations from packed and loose pots."
)

# Pot diameter in millimetres and number of pots per sleeve.
_PACKS = ((80, 40), (100, 30), (130, 20), (170, 15), (220, 10))


def make(n, seed):
    rng = random.Random(seed)
    aisles = max(1, (n + 47) // 48)
    bins, extra = divmod(n, aisles)
    rows = []
    for aisle in range(aisles, 0, -1):
        count = bins + (aisle <= extra)
        for slot in range(1, count + 1):
            diameter, size = rng.choice(_PACKS)
            sleeves = rng.randrange(8)
            loose = rng.randrange(size)
            # A reservation can be waiting for the next delivery.
            reserved = rng.randrange(2 * size + 1)
            stock = f"{sleeves}|{size}|{loose}|{reserved}"
            rows.append((aisle, slot, diameter, stock))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    sleeves, size, loose, reserved = map(int, row[3].split("|"))
    return sleeves * size + loose - reserved


def limit(n):
    return min(20, n)
