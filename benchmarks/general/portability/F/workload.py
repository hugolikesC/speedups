"""Locate the first open manufacturing order for a department and drawing."""

from random import Random


_DRAWING_BASE = 100_000


def project(row):
    """A two-digit department followed by a five-digit drawing number."""
    return row[2] * _DRAWING_BASE + row[3]


def special(rows, requests):
    """Keep only requested codes. Earlier orders overwrite later ones."""
    first = dict.fromkeys(requests, -1)
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        code = row[2] * _DRAWING_BASE + row[3]
        if code in first:
            first[code] = i
    return tuple(map(first.__getitem__, requests))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Assign the day's mix of request types to departments independently
    # of queue position. Stable sorting also handles equal random draws.
    followups = sorted(["repeat"] * 8 + ["active"] * 24 + ["planned"] * 8,
                       key=lambda _: draw())
    reorders = sorted([True] * 10 + [False] * 30, key=lambda _: draw())

    standard = (10_000 + pick(10_000), 20_000 + pick(10_000))
    ticket = 100_000 + pick(800_000)
    queue = []
    morning, afternoon = [], []
    proposal, revision = [], []

    for dept, (followup, reorder) in enumerate(zip(followups, reorders), 10):
        # Dispatch rows contain shift, ticket, department, drawing and units.
        for drawing in standard:
            for _ in range(2 + pick(3)):
                queue.append((pick(14), ticket, dept, drawing, 50 * (1 + pick(16))))
                ticket += 1

        # Local drawings have a run of open numbers followed by two designs
        # proposed for the next schedule. No ticket exists for either yet.
        start = 30_000 + pick(60_000)
        count = 6 + pick(9)
        planned = start + count
        for drawing in range(start, planned):
            queue.append((pick(14), ticket, dept, drawing, 1 + pick(100)))
            ticket += 1

        prefix = dept * _DRAWING_BASE
        stock = standard[pick(2)]
        morning.append(prefix + stock)
        if followup == "repeat":
            afternoon.append(prefix + stock)
        elif followup == "active":
            afternoon.append(prefix + start + pick(count))
        else:
            afternoon.append(prefix + planned)

        proposal.append(prefix + planned)
        second = start + pick(count) if reorder else planned + 1
        revision.append(prefix + second)

    # Ticket numbers are unique, so the first two fields resolve all ties.
    rows = tuple(sorted(queue))
    return {"ordinary": (rows, tuple(morning + afternoon)),
            "adverse": (rows, tuple(proposal + revision))}
