"""A hotel tracks two linen sizes and a running laundry bill."""

from itertools import cycle, islice
from random import Random


def _visit(kings, twins, king_rate, twin_rate, fee):
    # Deliver the last collection and collect the bins before servicing rooms.
    return (
        (1, 0, 1, 0, 0, 0, 0, -kings),
        (0, 0, 0, 0, 0, 0, 0, kings),
        (0, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 1, 0, -twins),
        (0, 0, 0, 0, 0, 0, 0, twins),
        (0, 0, 0, 0, 1, 0, 0, 0),
        (0, king_rate, 0, 0, twin_rate, 0, 1, fee),
    )


def _sunday(kings, twins):
    # Housekeeping continues while the laundry truck stays at the depot.
    return (
        (1, 0, 0, 0, 0, 0, 0, -kings),
        (0, 1, 0, 0, 0, 0, 0, kings),
        (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, -twins),
        (0, 0, 0, 0, 1, 0, 0, twins),
        (0, 0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    draw = Random(2 * seed if seed >= 0 else -2 * seed - 1).getrandbits
    # Monday opens with the preceding weekend in the bins and Friday's
    # collection at the laundry. Installed bedding is outside this stock.
    king_bin = 88 + draw(5)
    king_away = 29 + draw(4)
    king_ready = 192 + draw(5) - king_bin - king_away
    twin_bin = 2 * (44 + draw(4))
    twin_away = 2 * (14 + draw(3))
    twin_ready = 192 + 2 * draw(4) - twin_bin - twin_away
    state = (king_ready, king_bin, king_away, twin_ready, twin_bin, twin_away, 0)

    king_rate = 245 + draw(6)
    twin_rate = 145 + draw(6)
    fee = 1100 + draw(9)
    week = []
    for king_rooms, twin_rooms in ((34, 17), (21, 9), (20, 10), (24, 12), (29, 14)):
        kings = king_rooms + draw(4)
        twins = 2 * (twin_rooms + draw(3))
        week.append(_visit(kings, twins, king_rate, twin_rate, fee))
    saturday = _visit(
        41 + draw(4), 2 * (20 + draw(3)), king_rate + 40, twin_rate + 25, fee + 600
    )
    week.append(saturday)
    week.append(_sunday(47 + draw(4), 2 * (24 + draw(3))))
    return state, tuple(week), ticks


def direct(state, schedule, ticks):
    clean_k, bin_k, away_k, clean_t, bin_t, away_t, bill = state
    week = tuple(
        (day[0][2], day[1][-1], day[4][-1], day[6][1], day[6][4], day[6][-1])
        for day in schedule
    )
    for visit, kings, twins, king_rate, twin_rate, fee in islice(cycle(week), ticks):
        if visit:
            bill += fee + king_rate * bin_k + twin_rate * bin_t
            clean_k, bin_k, away_k = clean_k + away_k - kings, kings, bin_k
            clean_t, bin_t, away_t = clean_t + away_t - twins, twins, bin_t
        else:
            clean_k -= kings
            bin_k += kings
            clean_t -= twins
            bin_t += twins
    return clean_k, bin_k, away_k, clean_t, bin_t, away_t, bill
