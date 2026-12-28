"""Check seat availability on all legs of a changing shuttle timetable."""

from random import Random


def label():
    return (
        "Revise group seat holds across a day of shuttle departures",
        "Preview and dismiss substitute coaches against fixed bookings",
    )


def _journey(pick):
    # Most groups cross the town centre. Others take a shorter trip.
    if pick(3):
        return pick(5), 5 + pick(5)
    start = pick(9)
    return start, start + 1 + pick(9 - start)


def _bookings(pick):
    services = []
    for _ in range(12):
        capacity = (24, 32, 40, 48)[pick(4)]
        available = [0] * 10
        passengers = capacity - 1 - pick(4)
        while passengers:
            size = min(passengers, 1 + pick(4))
            start, stop = _journey(pick)
            available[start] -= size
            available[stop] += size
            passengers -= size
        services.append((capacity, tuple(available)))
    return tuple(services)


def _holds(initial, pick):
    changes = [list(profile) for _, profile in initial]
    edits = []

    def revise(service, start, stop, seats):
        profile = changes[service]
        profile[start] -= seats
        profile[stop] += seats
        edits.append((service, (initial[service][0], tuple(profile))))

    # Four desks handle a prospective group each. A move releases the
    # original hold before issuing a separately visible replacement.
    active = [None] * 4
    for _ in range(64):
        desk = pick(len(active))
        if active[desk] is None:
            key = pick(len(initial))
            start, stop = _journey(pick)
            size = 5 + pick(10)
            revise(key, start, stop, size)
        else:
            key, start, stop, size = active[desk]
            action = pick(6)
            if action < 2:
                revise(key, start, stop, -size)
                active[desk] = None
                continue
            if action == 2:
                revise(key, start, stop, -size)
                key = (key + 1 + pick(2)) % len(initial)
                revise(key, start, stop, size)
            else:
                amount = 1 + pick(3)
                if size > amount and pick(2):
                    amount = -amount
                revise(key, start, stop, amount)
                size += amount
        active[desk] = key, start, stop, size
    return tuple(edits)


def _previews(initial, pick):
    edits = []
    for _ in range(3):
        for key, original in enumerate(initial):
            seats = (16, 20, 27, 35, 45, 52)[pick(6)]
            edits.append((key, (seats, original[1])))
            edits.append((key, original))
    return tuple(edits)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    initial = _bookings(pick)
    return {
        "ordinary": ("stock", initial, _holds(initial, pick)),
        "adverse": ("stock", initial, _previews(initial, pick)),
    }


def _required(profile):
    """Seats needed by the busiest leg, including the empty starting load."""
    load = peak = 0
    for change in profile:
        load -= change
        if load > peak:
            peak = load
    return peak


def special(payload):
    """Retain one current seat requirement per departure and a failure count."""
    operation, initial, edits = payload
    if operation != "stock":
        raise ValueError(operation)
    cache = []
    failures = 0
    for seats, profile in initial:
        need = _required(profile)
        over = seats < need
        failures += over
        cache.append((profile, need, over))

    answers = [not failures]
    for key, (seats, profile) in edits:
        prior, need, was_over = cache[key]
        if profile != prior:
            need = _required(profile)
        over = seats < need
        failures += over - was_over
        cache[key] = profile, need, over
        answers.append(not failures)
    return tuple(answers)
