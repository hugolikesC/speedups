"""Compute van surcharges with a single checkpoint and a crossing count.

The route eventually stays on a circuit. Watch for a return to the stop
at the beginning of each successive block of 1, 2, 4, ... legs. Once a
block starts on the circuit and covers a lap, the return is certain.

At a return, the increase in crossings includes the closing leg. Skip as
many more full laps as fit without moving the van, then walk the remaining
fraction of a lap. This takes constant space and work bounded by a constant
multiple of the number of stops, even if the whole circuit is in one zone.
"""


def total(n, start, links, zones, fee):
    stop = checkpoint = start
    zone = zones[start]
    crossings = saved = 0
    block = 1
    elapsed = 0

    while n:
        stop = links[stop]
        next_zone = zones[stop]
        if next_zone != zone:
            crossings += 1
        zone = next_zone
        elapsed += 1
        n -= 1

        if stop == checkpoint:
            extra_laps, n = divmod(n, elapsed)
            crossings += extra_laps * (crossings - saved)
        elif elapsed == block:
            checkpoint = stop
            saved = crossings
            block *= 2
            elapsed = 0

    return crossings * fee
