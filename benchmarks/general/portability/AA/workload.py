"""Pairwise calendar checks for groups of adjoining meeting rooms."""

from random import Random


_SETUP = (0, 10, 20, 45)
_CLEAR = (0, 5, 15, 30)


def compute(row):
    """Return the booking decision and the minimum delay in minutes."""
    if not (row[0] & row[5]):
        return (0, 0)

    incumbent, proposal = row[3], row[8]
    gap = row[1] - row[7]
    if gap >= 0:
        # The proposed meeting might fit before the existing booking.
        required = _SETUP[incumbent] + _CLEAR[proposal]
        if incumbent >= 2:
            required += 5 * ((row[4] - 1) // 25)
        if proposal >= 2:
            required += 5 * ((row[9] - 1) // 50)
        if gap >= required:
            return (0, 0)

    delay = row[2] - row[6] + _CLEAR[incumbent] + _SETUP[proposal]
    if incumbent >= 2:
        delay += 5 * ((row[4] - 1) // 50)
    if proposal >= 2:
        delay += 5 * ((row[9] - 1) // 25)
    if delay <= 0:
        return (0, 0)
    return (1 if delay <= row[10] else 2, delay)


def special(rows, requests):
    """Direct batch check with locally bound policy tables and fields."""
    start_cost, end_cost = _SETUP, _CLEAR
    answers = []
    put = answers.append
    for mask, a, b, t, n, wanted, x, y, u, m, limit in rows:
        if not (mask & wanted):
            put((0, 0))
            continue
        if y <= a:
            margin = a - y - start_cost[t] - end_cost[u]
            if t >= 2:
                margin -= 5 * ((n - 1) // 25)
            if u >= 2:
                margin -= 5 * ((m - 1) // 50)
            if margin >= 0:
                put((0, 0))
                continue
        move = b + end_cost[t] + start_cost[u] - x
        if t >= 2:
            move += 5 * ((n - 1) // 50)
        if u >= 2:
            move += 5 * ((m - 1) // 25)
        if move <= 0:
            put((0, 0))
        else:
            put((1 if move <= limit else 2, move))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    def booking(first, width, start, duration, tier):
        mask = ((1 << width) - 1) << first
        guests = 1 + pick(25 * width)
        return mask, start, start + duration, tier, guests

    def schedule():
        confirmed = []
        for base in (540, 780, 1020):
            # Open the partition walls within four contiguous room groups.
            cuts = list(range(1, 8))
            edges = [0] + sorted(cuts.pop(pick(size)) for size in (7, 6, 5)) + [8]
            vacant = pick(4)
            for i in range(4):
                if i != vacant:
                    confirmed.append(booking(edges[i], edges[i + 1] - edges[i],
                                             base + 5 * pick(4), 45 + 5 * pick(10),
                                             pick(4)))
        return tuple(confirmed)

    ordinary, adverse = [], []
    for _ in range(12):
        fixed = schedule()
        for _ in range(3):
            width = 1 + pick(3)
            small = booking(pick(9 - width), width, 480 + 5 * pick(121),
                            45 + 5 * pick(13), pick(4))
            width = 5 + pick(4)
            conference = booking(pick(9 - width), width, 510 + 5 * pick(13),
                                 390 + 5 * pick(19), 2 + pick(2))
            for rows, proposal in ((ordinary, small), (adverse, conference)):
                flexibility = (0, 15, 30, 60, 90)[pick(5)]
                for existing in fixed:
                    rows.append(existing + proposal + (flexibility,))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
