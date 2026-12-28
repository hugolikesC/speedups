"""Quote equipment for one event against two existing group bookings."""

from random import Random


# Half-hour slots for handling at the depot or venue, excluding travel.
_BEFORE = (0, 1, 2, 6)
_AFTER = (0, 1, 2, 4)


def compute(row):
    tier = row[5]
    travel = row[6] if tier >= 2 else 0
    start = row[3] - _BEFORE[tier] - travel
    stop = row[4] + _AFTER[tier] + travel
    need = row[2]
    free = row[0] - row[1]
    if free == 0:
        return start, stop, 0, need

    tier = row[10]
    travel = row[11] if tier >= 2 else 0
    a = row[8] - _BEFORE[tier] - travel
    b = row[9] + _AFTER[tier] + travel
    first = row[7] if a < stop and start < b else 0

    tier = row[15]
    travel = row[16] if tier >= 2 else 0
    c = row[13] - _BEFORE[tier] - travel
    d = row[14] + _AFTER[tier] + travel
    peak = first
    if c < stop and start < d:
        second = row[12]
        if a < d and c < b:
            peak += second
        elif second > peak:
            peak = second

    spare = free - peak
    offered = 0 if spare < 0 else min(need, spare)
    return start, stop, offered, need - offered


def special(rows, requests):
    """Direct batch loop with the three stock windows expanded inline."""
    before, after = _BEFORE, _AFTER
    answers = []
    for (stock, offline, need, start, stop, t, trip,
         one, a, b, t1, trip1, two, c, d, t2, trip2) in rows:
        if t < 2:
            trip = 0
        if t1 < 2:
            trip1 = 0
        if t2 < 2:
            trip2 = 0
        start -= before[t] + trip
        stop += after[t] + trip
        a -= before[t1] + trip1
        b += after[t1] + trip1
        c -= before[t2] + trip2
        d += after[t2] + trip2

        if b <= start or stop <= a:
            one = 0
        if d <= start or stop <= c:
            two = 0
        if b <= c or d <= a:
            used = one if one >= two else two
        else:
            used = one + two
        available = stock - offline - used
        fill = need if available >= need else available if available > 0 else 0
        answers.append((start, stop, fill, need - fill))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def booking(stock, start):
        units = 1 + pick(stock // 2)
        return units, start, start + 3 + pick(16), pick(4), 1 + pick(6)

    def inventory():
        stock = 12 + pick(109)
        offline = pick(1 + stock // 6)
        first = booking(stock, 12 + pick(14))
        second = booking(stock, 16 + pick(18))
        return (stock, offline), first + second

    ordinary = []
    for _ in range(36):
        pool, commitments = inventory()
        for _ in range(4):
            proposal = booking(pool[0], 8 + pick(30))
            units, start, stop, tier, trip = proposal
            alternative = (tier + 1 + pick(3)) % 4
            ordinary.append(pool + proposal + commitments)
            ordinary.append(pool + (units, start, stop, alternative, trip) + commitments)

    adverse = []
    for _ in range(len(ordinary)):
        pool, commitments = inventory()
        proposal = booking(pool[0], 8 + pick(30))
        adverse.append(pool + proposal + commitments)

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
