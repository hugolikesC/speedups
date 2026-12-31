"""Door availability at a freight terminal with a repeating appointment book."""


def generate(seed, ticks):
    # A scenario selects a booking profile, a load adjustment, initial
    # changeovers and two flags per window for duration and turnover.
    code = 2 * seed if seed >= 0 else -2 * seed - 1
    profile = (
        (9, 12, 14, 10),
        (13, 11, 9, 12, 14),
        (8, 10, 13, 11, 14, 12),
        (10, 13, 14, 12, 9, 12, 11),
    )[code & 3]
    bookings = tuple(value + ((code >> 2) & 1) for value in profile)
    held = 1 + ((code >> 3) & 3)
    state = (bookings[0], held, 0, 0, 0)
    lengths = (15, 20, 10, 15, 25, 15, 10)
    steps = []
    for i, (busy, following) in enumerate(zip(bookings, bookings[1:] + bookings[:1])):
        flags = code >> (5 + 2 * i)
        minutes = lengths[i] + 5 * (flags & 1)
        exchanges = 1 + ((flags >> 1) & 1) + int(busy >= 13)
        departures = exchanges + max(0, busy - following)
        steps.append((
            (1, 0, 0, 0, 0, following - busy),
            (0, 0, 0, 0, 0, departures),
            (-minutes, -minutes, 1, 0, 0, 20 * minutes),
            (minutes, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, departures),
        ))
    return state, tuple(steps), ticks


def direct(state, schedule, ticks):
    busy, held, free_minutes, truck_minutes, completed = state
    cycles, tail = divmod(ticks, len(schedule))
    for cycle in range(cycles + bool(tail)):
        windows = schedule if cycle < cycles else schedule[:tail]
        for change, release, free, occupied, _ in windows:
            minutes = occupied[0]
            free_minutes += free[5] - minutes * (busy + held)
            truck_minutes += minutes * busy
            completed += release[5]
            busy += change[5]
            held = release[5]
    return busy, held, free_minutes, truck_minutes, completed
