"""Schedule totals that test where Python binds a loop variable.

A large inner range can live entirely in a generator's code. A large
argument can also be hidden by an index of the same name. The distinction
between the first iterable and later ones affects even short schedules.
"""


def inspection_hours(days, hours):
    """Sum the start hours of hourly checks measured from the first midnight."""
    total = 0
    for day in range(days):
        for hour in range(hours):
            total += 24 * day + hour
    return total


def queue_minutes(riders, spacing):
    """The first rider departs immediately. Each following rider waits longer."""
    # Python evaluates the first range in the function's scope.
    return sum(riders * spacing for riders in range(riders))


def lamp_minutes(days, lamps):
    """A daytime display runs for twelve hours.
    One extra lamp joins the display each morning after the first.
    """
    # Only the generator contains the full length of a day shift.
    return sum(lamps + day for day in range(days) for minute in range(720))


def waiting_penalty(shifts):
    """Each shift starts a new queue. Score each wait in squared minutes."""
    return sum(
        sum(wait * wait for wait in range(385))
        for shift in range(shifts)
    )


def block_minutes(days, block):
    """A whole-day report ignores the selected block ID on the request."""
    # Each block lasts one minute longer than its predecessor.
    return sum(15 + block for day in range(days) for block in range(16))


def shadowed_hours(days, hours):
    """An attempted rewrite of inspection_hours with a name collision."""
    # The second range runs inside the generator. Its hours is a local
    # that has no value yet. An empty outer range never reads it.
    return sum(24 * day + hours for day in range(days) for hours in range(hours))


def cases():
    return [
        (inspection_hours, (16, 23), {}),
        (inspection_hours, (16,), {"hours": 24}),
        (inspection_hours, (), {"hours": 23, "days": 17}),
        (queue_minutes, (383, 3), {}),
        (queue_minutes, (384,), {"spacing": 3}),
        (queue_minutes, (), {"spacing": 3, "riders": 385}),
        (queue_minutes, (1, 10**15), {}),
        (lamp_minutes, (0, 4), {}),
        (lamp_minutes, (1, 4), {}),
        (lamp_minutes, (), {"lamps": 4, "days": 8}),
        (waiting_penalty, (0,), {}),
        (waiting_penalty, (1,), {}),
        (waiting_penalty, (), {"shifts": 3}),
        (block_minutes, (1, 10**15), {}),
        (block_minutes, (24, 2), {}),
        (block_minutes, (24,), {"block": 10**15}),
        (block_minutes, (), {"block": 3, "days": 25}),
        (shadowed_hours, (0, 24), {}),
        (shadowed_hours, (1, 24), {}),
        (shadowed_hours, (), {"days": 17, "hours": 24}),
    ]
