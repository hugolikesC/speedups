"""Find the first scheduled component ticket for a cell and service tier."""

from bisect import bisect_left
from random import Random


_TIER_ENDS = (4, 8, 24, 72, 168, 720)


def project(row):
    """Return the cell number followed by the one-digit turnaround tier."""
    return 10 * row[2] + 1 + bisect_left(_TIER_ENDS, row[5] - row[4])


def special(rows, requests):
    """Build a first-position index in schedule order for this batch."""
    first = {}
    remember = first.setdefault
    for i, row in enumerate(rows):
        tier = 1 + bisect_left(_TIER_ENDS, row[5] - row[4])
        remember(10 * row[2] + tier, i)
    return tuple(first.get(key, -1) for key in requests)


def _schedule(draw, frame_cells, insert_cells, lead_hours):
    tickets = []
    for order in range(10001, 10385):
        quantity = 1 + draw(40)
        lead = lead_hours[draw(len(lead_hours))]
        start = 2048 + draw(164)
        booked = start - draw(lead // 2 + 1)
        due = booked + lead
        frame = frame_cells[draw(len(frame_cells))]
        insert = insert_cells[draw(len(insert_cells))]
        # Both components can start independently within the next four hours.
        window = min(4, due - start)
        tickets.append((order, 1, frame, quantity, booked, due, start + draw(window)))
        tickets.append((order, 2, insert, quantity, booked, due, start + draw(window)))
    tickets.sort(key=lambda row: row[6])
    return tuple(tickets)


def _panel(draw, cells, tiers):
    order = list(cells)
    for i in range(len(order) - 1, 0, -1):
        j = draw(i + 1)
        order[i], order[j] = order[j], order[i]
    return tuple(10 * cell + tier for cell in order for tier in tiers)


def cases(seed):
    sample = Random(seed).random

    def draw(n):
        return int(sample() * n)

    planned = (36, 48, 72, 96, 120, 168, 240, 360, 504, 720, 1008, 1440)
    ordinary = _schedule(draw, (1, 2, 3, 4, 5, 6), (7, 8, 9, 10, 11, 12),
                         (2, 4, 6, 8, 16, 24) + planned)
    panels = (
        ((1, 2, 7, 8), (1, 2, 3, 4)),
        ((3, 4, 9, 10), (1, 3, 4, 5)),
        ((5, 6, 11, 12), (1, 3, 5, 6)),
        ((2, 5, 8, 13), (1, 3, 5, 7)),
    )
    requests = tuple(key for cells, tiers in panels
                     for key in _panel(draw, cells, tiers))

    maintenance = _schedule(draw, (1, 2, 4, 5), (7, 8, 10, 11), planned)
    audit = _panel(draw, range(1, 14), range(1, 8))
    return {"ordinary": (ordinary, requests), "adverse": (maintenance, audit)}
