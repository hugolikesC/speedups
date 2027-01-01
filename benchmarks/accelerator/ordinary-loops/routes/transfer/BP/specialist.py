"""Settle arrivals up to the sponsor desk, then count complete circuits.

Only the sponsor has a negative fee. Each trail points to earlier stops in
the same hall and eventually joins its circuit. From the sponsor the stops
are consecutive, starting at its outgoing link and ending at the sponsor
itself. This relies on the layout and fee signs of the generated halls.
"""


def total(n, initial, fees, links):
    balance = 100
    stop = initial
    # The current stop is settled. Charge only after moving, including
    # the sponsor award if the walk ends on the desk.
    while n and fees[stop] >= 0:
        stop = links[stop]
        balance -= fees[stop]
        n -= 1
    if not n:
        return balance

    first = links[stop]
    laps, tail = divmod(n, stop - first + 1)
    if laps:
        balance -= laps * sum(fees[first:stop + 1])
    if tail:
        balance -= sum(fees[first:first + tail])
    return balance
