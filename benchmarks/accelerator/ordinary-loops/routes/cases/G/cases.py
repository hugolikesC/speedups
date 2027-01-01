"""Calendar intersections with extra eligibility checks and early stopping."""


def common(start, stop, step, first, last, gap):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    return sum(day in slots for day in days)


def shorter(start, stop, step, first, last, gap):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    if len(days) > len(slots):
        days, slots = slots, days
    return sum(1 for day in days if day in slots)


def approved(start, stop, step, first, last, gap, allowed):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    return sum(1 for day in days if day in slots if day in allowed)


def paired(start, stop, step, first, last, gap, delay):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    return sum(day in slots and day + delay in slots for day in days)


def before(start, stop, step, first, last, gap, cutoff):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    count = 0
    for day in days:
        if day == cutoff:
            break
        if day in slots:
            count += 1
    return count


def through(start, stop, step, first, last, gap, closures):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    count = 0
    for day in days:
        if day in slots:
            count += 1
            if day in closures:
                return count
    return count


def reserve(start, stop, step, first, last, gap, bookings):
    days = range(start, stop, step)
    slots = range(first, last, gap)
    count = 0
    for day in days:
        if day in slots and day not in bookings:
            bookings.append(day)
            count += 1
            if count == 2:
                break
    return count


def cases():
    forward = (0, 722, 1, 10, 722, 4)
    reverse = (1300, -1, -2, 4, 1302, 3)
    crossing = (-640, 640, 3, 720, -750, -2)
    disjoint = (0, 1024, 2, 1, 1025, 2)
    calls = []
    for args in (forward, reverse, crossing, disjoint):
        calls.extend((
            (common, args, {}),
            (shorter, args, {}),
            (approved, args, {"allowed": (10, 10, 14, 1300, -640)}),
            (paired, args, {"delay": args[5]}),
            (paired, args, {"delay": 1}),
        ))
    calls.extend((
        (common, (6, 6, -1, 1, 4, 1), {}),
        (shorter, (5, 6, True, 5, 4, -1), {}),
        (common, (0, 9, 0, 4, 7, 1), {}),
        (shorter, (0, 0, 1, 1, 8, 0), {}),
        (common, (0, 6, 1, 2, 5, 1.0), {}),
        (approved, disjoint, {"allowed": None}),
        (approved, forward, {"allowed": None}),
        (before, forward, {"cutoff": 10}),
        (before, forward, {"cutoff": 17}),
        (before, reverse, {"cutoff": 1294}),
        (before, reverse, {"cutoff": 1295}),
        (through, forward, {"closures": [9, 10]}),
        (through, reverse, {"closures": [1294, 4]}),
        (through, crossing, {"closures": [-640, -634]}),
        (through, disjoint, {"closures": None}),
        (reserve, forward, {"bookings": [10, 18]}),
        (reserve, reverse, {"bookings": []}),
        (reserve, crossing, {"bookings": ()}),
        (paired, disjoint, {"delay": None}),
        (paired, crossing, {"delay": None}),
        (through, reverse, {"closures": None}),
        (before, forward, {"cutoff": 14.0}),
    ))
    return calls
