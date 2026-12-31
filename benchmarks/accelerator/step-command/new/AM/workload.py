"""Pay-at-entry ticket ledger for a timed exhibition."""

from itertools import cycle, islice
from random import Random


def _session(topup, advance, walkins, price):
    # Reserved now, reserved next, tickets issued, receipts in cents.
    return (
        (0, 1, 0, 0, topup),
        (0, 0, 0, 0, advance),
        (1, 0, 1, 0, walkins),
        (price, 0, 0, 1, price * walkins),
    )


def generate(seed, ticks):
    draw = Random(seed).getrandbits
    morning = 1200 + 50 * draw(3)
    afternoon = morning + 300
    evening = morning - 250
    # The opening ledger includes one earlier day with its own attendance.
    a, b, c = 24 + draw(4), 56 + draw(4), 16 + draw(4)
    state = (
        24 + draw(4),
        32 + draw(4),
        a + b + c,
        a * morning + b * afternoon + c * evening,
    )
    schedule = (
        _session(10 + draw(3), 12 + draw(4), 8 + draw(3), morning),
        _session(4 + draw(3), 16 + draw(4), 16 + draw(4), afternoon),
        _session(3 + draw(3), 32 + draw(4), 4 + draw(3), evening),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    due, following, issued, receipts = state
    sessions = tuple(
        (step[0][-1], step[1][-1], step[2][-1], step[3][0])
        for step in schedule
    )
    for topup, advance, walkins, price in islice(cycle(sessions), ticks):
        admitted = due + walkins
        issued += admitted
        receipts += admitted * price
        due, following = following + topup, advance
    return due, following, issued, receipts
