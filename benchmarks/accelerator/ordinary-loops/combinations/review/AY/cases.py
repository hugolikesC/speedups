"""Two warehouse pickers rotate through numbered bays at fixed intervals.

A match means both request the same bay in that second. Some layouts
exclude the shared parking position, reverse a picker or link its last
few stops back to existing bays. Those changes alter the conflict count.
"""


def conflicts(seconds, front, back, *, bays=8):
    return sum((t // front) % bays == (t // back) % bays for t in range(seconds))


def clear_seconds(seconds, front, back):
    return sum((t // front) % 6 != (t // back) % 6 for t in range(seconds))


def missing_stop(seconds, front, back, bays):
    return sum(
        (t // front) % bays == (t // back) % (bays - 1)
        for t in range(seconds)
    )


def working_bays(seconds, front, back, bays):
    return sum(
        (t // front) % bays == (t // back) % bays != 0
        for t in range(seconds)
    )


def reverse_order(seconds, front, back, bays):
    return sum(
        (t // front) % bays == -(t // back) % bays
        for t in range(seconds)
    )


def linked_stops(seconds, front, back, bays, destinations):
    return sum(
        (t // front) % bays == (t // back) % bays % destinations
        for t in range(seconds)
    )


def cases():
    return (
        (conflicts, (900, 14, 21), {}),
        (conflicts, (900, 14, 21), {"bays": -8}),
        (conflicts, (900, 14, 21), {"bays": 2.5}),
        (conflicts, (420, 5, 9), {"bays": False}),
        (conflicts, (420, 5, 9), {"bays": True}),
        (conflicts, (420, 5, 9), {"bays": "8"}),
        (conflicts, (0, 8, 3), {"bays": None}),
        (conflicts, (8, 8, 3), {"bays": None}),
        (conflicts, (401, 4, 9), {"bays": 49}),
        (clear_seconds, (500, 16, 7), {}),
        (clear_seconds, (500, -16, -7), {}),
        (clear_seconds, (512.0, 16, 7), {}),
        (missing_stop, (900, 14, 21, 8), {}),
        (missing_stop, (599, 1, 5, 1), {}),
        (missing_stop, (44, 4, 5, -3), {}),
        (working_bays, (9, 14, 21, 8), {}),
        (working_bays, (900, 14, 21, 8), {}),
        (reverse_order, (900, 14, 21, 8), {}),
        (linked_stops, (900, 14, 21, 8, 3), {}),
        (linked_stops, (900, 14, 21, 8, 0), {}),
    )
