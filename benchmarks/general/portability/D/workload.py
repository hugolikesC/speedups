"""Find the first unanswered message linked to each support handover card."""

from random import Random


_SERIAL_SPACE = 1_000_000


def project(row):
    """A printed ticket number has a department prefix and six local digits."""
    return row[1] * _SERIAL_SPACE + row[2]


def special(rows, requests):
    """Keep positions only for tickets mentioned on the supplied cards."""
    positions = dict.fromkeys(requests, -1)
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        ticket = row[1] * _SERIAL_SPACE + row[2]
        if ticket in positions:
            # Walking backwards leaves the earliest matching position last.
            positions[ticket] = i
    return tuple(map(positions.__getitem__, requests))


def cases(seed):
    """One inbox snapshot and the current and previous shifts' checklists."""
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    def choose(items, count):
        pool = list(items)
        return tuple(pool.pop(pick(len(pool))) for _ in range(count))

    desks = range(10, 70)
    cleared = choose(desks, 6)
    carried = choose(desks, 12)
    new_flags = choose((d for d in desks if d not in cleared), 6)
    old_flags = choose(carried, 6)
    messages = []

    def pending(minute, desk, serial, flagged):
        messages.append((minute, desk, serial, 1))
        if flagged:
            follow_up = minute + 1 + pick(960 - minute)
            messages.append((follow_up, desk, serial, 2))

    current, previous = [], []
    for desk in desks:
        # Local ticket numbers advance in intake order within one department.
        old = 1000 + pick(9000)
        count = 7 + pick(9)
        marked = old + 1 + pick(count)
        previous.append(desk * _SERIAL_SPACE + old)
        current.append(desk * _SERIAL_SPACE + marked)

        if desk in carried:
            pending(pick(480), desk, old, desk in old_flags)
        arrivals = sorted(480 + pick(480) for _ in range(count))
        for serial, minute in enumerate(arrivals, old + 1):
            if serial == marked and desk in cleared:
                continue
            pending(minute, desk, serial, serial == marked and desk in new_flags)

    def cards(numbers, flags):
        # Each escalation also appears on the supervisor's short list.
        return tuple(numbers) + tuple(numbers[d - desks.start] for d in flags)

    rows = tuple(sorted(messages))
    return {
        "ordinary": (rows, cards(current, new_flags)),
        "adverse": (rows, cards(previous, old_flags)),
    }
