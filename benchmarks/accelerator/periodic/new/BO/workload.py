"""Track printed guides on exhibit carts, in storage and through inspection."""


def _wave(entrance, gallery, exit_pickups, sleeve, delivery):
    return (
        (0, 0, 1, 0, 0, 0, sleeve - exit_pickups),
        (1, 0, 0, 0, 0, 0, -entrance),
        (0, 1, 0, 0, 0, 0, -gallery),
        (0, 0, 0, 1, 0, 0, delivery - sleeve),
        (0, 0, 0, 0, 1, 0, entrance + gallery + exit_pickups),
        (0, 0, 1, 0, 0, 1, -exit_pickups),
    )


def generate(seed, ticks):
    """Build the stock record and four overlapping tour slots."""
    sleeve = 24 + (seed & 15)
    small = 1 + ((seed >> 4) & 3)
    large = 5 + ((seed >> 6) & 3)
    gallery = 3 + ((seed >> 8) & 3)
    last = 1 + ((seed >> 10) & 3)

    # Each tour has three pickup points. Four tours use four sleeves.
    bookings = (
        (sleeve - small, gallery + 1, last),
        (sleeve + large, gallery + 2, last + 1),
        (sleeve + small, gallery - 1, last + 2),
        (sleeve - large, gallery, last + 1),
    )
    tours = tuple((total - middle - end, middle, end)
                  for total, middle, end in bookings)
    schedule = tuple(
        _wave(tours[i][0], tours[i - 1][1], tours[i - 2][2],
              sleeve, 4 * sleeve if i == 3 else 0)
        for i in range(4)
    )

    # Two tours are already partway through the exhibit when counting starts.
    entry = sum(tours[0]) + 14 + ((seed >> 12) & 7)
    midway = sum(tours[-1][1:]) + 17 + ((seed >> 15) & 7)
    outgoing = tours[-2][2] + 20 + ((seed >> 18) & 7)
    storage = 4 * sleeve + ((seed >> 21) & 31)
    return (entry, midway, outgoing, storage, 0, 0), schedule, ticks


def direct(state, schedule, ticks):
    """Process each slot, including checks on copies kept for the next tour."""
    if not ticks:
        return state
    entry, midway, outgoing, storage, issued, inspected = state
    plan = tuple(tuple(row[-1] for row in step) for step in schedule)
    for i in range(ticks):
        back, front, middle, stock, taken, last = plan[i % 4]
        inspected += outgoing + last
        issued += taken
        storage += stock
        entry, midway, outgoing = outgoing + back, entry + front, midway + middle
    return entry, midway, outgoing, storage, issued, inspected
