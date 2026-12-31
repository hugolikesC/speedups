"""Arrival-time imbalance for two gallery groups walking toward one exhibit."""

from random import Random


def generate(seed, n):
    """Return strict walking intervals and their squared arrival gap in square seconds."""
    rng = Random(seed)
    eastbound = rng.randint(4, 12)
    westbound = rng.randint(4, 12)
    briefing = rng.randint(1, 9)
    east, exhibit, west = ("var", 0), ("var", 1), ("var", 2)
    from_west = ("*", eastbound, ("-", exhibit, west))
    from_east = ("*", westbound, ("-", east, exhibit))
    gap = ("-", ("+", briefing, from_west), from_east)
    return ((n,), (0, 1), (0, 0, 1)), ("*", gap, gap)


def direct(bounds, expr):
    """Visit each pair of starting bays and each possible meeting exhibit."""
    (bays,), (meeting_offset, meeting_step), (west_offset, _, west_step) = bounds
    _, gap, _ = expr
    _, (_, briefing, (_, eastbound, _)), (_, westbound, _) = gap
    total = 0
    for east in range(bays):
        for exhibit in range(meeting_offset + meeting_step * east):
            fixed = briefing + eastbound * exhibit - westbound * (east - exhibit)
            for west in range(west_offset + west_step * exhibit):
                difference = fixed - eastbound * west
                total += difference * difference
    return total
