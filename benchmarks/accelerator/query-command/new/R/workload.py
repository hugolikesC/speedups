"""Shelf occupancy across trial packings of upright film reels."""

SOURCE = "sum((lot[1] * (tin[1] + tin[2]) + (lot[1] - 1) * kit[1] + kit[2] + kit[3]) * (stay[2] - stay[1]) for lot in lots for tin in tins for kit in kits for stay in stays)"


def direct(data):
    lots = data["lots"]
    tins = data["tins"]
    kits = data["kits"]
    stays = data["stays"]
    return sum(
        (lot[1] * (tin[1] + tin[2]) + (lot[1] - 1) * kit[1] + kit[2] + kit[3])
        * (stay[2] - stay[1])
        for lot in lots
        for tin in tins
        for kit in kits
        for stay in stays
    )


def generate(seed, n):
    """Draw n observations per table from fixed integer populations."""
    state = seed % 2147483646 + 1

    def draw(bound):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % bound

    reels = (1, 1, 1, 2, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10, 12, 16)
    cans = ((24, 2, 180), (25, 2, 190), (26, 3, 210), (28, 3, 220))
    dividers = (1, 1, 2, 2, 2, 3, 4)
    durations = (7, 14, 28, 28, 56, 90, 90, 180, 365, 730)
    lots, tins, kits, stays = [], [], [], []
    for serial in range(1, n + 1):
        lots.append((serial, reels[draw(len(reels))], 1 + draw(60), 1 + draw(12)))

        body, lid, mass = cans[draw(len(cans))]
        tins.append((serial, body, lid, mass + draw(11) - 5))

        gap = dividers[draw(len(dividers))]
        front = 4 + 2 * draw(4)
        back = front if draw(4) else 4 + 2 * draw(4)
        kits.append((serial, gap, front, back))

        start = draw(1095)
        days = durations[draw(len(durations))]
        stays.append((serial, start, start + days, 1 + draw(6)))
    return {
        "lots": tuple(lots),
        "tins": tuple(tins),
        "kits": tuple(kits),
        "stays": tuple(stays),
    }
