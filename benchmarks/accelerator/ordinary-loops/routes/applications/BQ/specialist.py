"""Net deposit credit for the lighting-stand shuttle.

Only the depot posts a negative amount. Once we find it, the route must
return to it through the regular sites. If the initial stop comes first,
the walk began on that circuit and the credits seen before the depot are
also part of the lap. Otherwise those credits are collected just once.
This visits each reachable stop once for discovery and at most one more
partial lap, with constant extra space.
"""


def total(n, initial, links, credits):
    stop = initial
    remaining = n
    prefix = 0
    while remaining and (amount := credits[stop]) > 0:
        prefix += amount
        remaining -= 1
        stop = links[stop]
    if not remaining:
        return prefix

    # Include the depot fee once, then follow the regular sites.
    depot = stop
    lap = amount
    length = 1
    stop = links[depot]
    while length < remaining and stop != initial and stop != depot:
        lap += credits[stop]
        length += 1
        stop = links[stop]
    if length == remaining:
        return prefix + lap

    # The repeated stop is the origin for both full laps and the tail.
    if stop == initial:
        lap += prefix
        length += n - remaining
        prefix = 0
        remaining = n
    laps, tail = divmod(remaining, length)
    balance = prefix + laps * lap
    for _ in range(tail):
        balance += credits[stop]
        stop = links[stop]
    return balance
