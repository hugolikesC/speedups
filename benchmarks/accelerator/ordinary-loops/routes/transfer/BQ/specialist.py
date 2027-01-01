"""Compute the shuttle countdown after the depot approach and service laps."""


def total(n, initial, next_stop, changes):
    # Follow at most six depot legs. A leg uses the departing stop's change.
    stop = initial
    lap_size = len(changes)
    approach = 0
    while n and stop:
        approach += changes[stop]
        stop = next_stop[stop]
        lap_size -= 1
        n -= 1

    remaining = 120 + approach
    if not n:
        return remaining

    # At terminal zero, all depot checkpoints have been visited exactly
    # once. Removing their contribution from the table sum gives one lap.
    laps, extra = divmod(n, lap_size)
    if laps:
        remaining += laps * (sum(changes) - approach)
    if extra:
        # Service stops depart in order from zero, including the advance
        # of the deadline on the very first departure of a partial lap.
        remaining += sum(changes[:extra])
    return remaining
