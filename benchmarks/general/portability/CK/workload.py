"""Preview a proposed stock transfer after each change to a planning form."""

import random


def compute(row):
    source = row[0]
    arriving = row[3] + row[4]
    room = max(0, row[5] - arriving)
    mode = row[9]
    if mode == 0:
        wanted = row[10]
    elif mode == 1:
        wanted = max(0, row[6] * row[11] - arriving)
    else:
        wanted = room

    if not wanted or not room:
        return 0, 0, source, arriving, wanted
    available = source - row[1] - row[2]
    if available <= 0:
        return 0, 0, source, arriving, wanted

    packing = row[12]
    lot = 1 if packing == 0 else row[7]
    if packing == 2:
        lot *= row[8]
    capacity = min(available, room)
    if mode == 1:
        lots = min((wanted + lot - 1) // lot, capacity // lot)
    else:
        lots = min(wanted, capacity) // lot
    sent = lots * lot
    return sent, lots, source - sent, arriving + sent, wanted - sent


def special(rows, requests):
    """Fused batch implementation using local fields and one final rounding."""
    answers = []
    for (source, held, floor, dest, inbound, maximum, daily, carton, stack,
         mode, manual, days, packing) in rows:
        before = dest + inbound
        space = maximum - before
        if space < 0:
            space = 0
        limit = source - held - floor
        if limit > space:
            limit = space

        if mode == 0:
            goal = manual
        elif mode == 1:
            goal = daily * days - before
            if goal < 0:
                goal = 0
        else:
            goal = space

        if limit <= 0 or not goal:
            sent = lots = 0
        elif packing == 0:
            sent = lots = goal if goal < limit else limit
        else:
            size = carton if packing == 1 else carton * stack
            bound = goal + size - 1 if mode == 1 else goal
            lots = (bound if bound < limit else limit) // size
            sent = lots * size
        answers.append((sent, lots, source - sent, before + sent, goal - sent))
    return tuple(answers)


def cases(seed):
    rng = random.Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def different(old, low, high):
        value = low + pick(high - low)
        return value + (value >= old)

    cartons = (4, 6, 8, 12, 24)
    ordinary = []
    for _ in range(16):
        carton = cartons[pick(len(cartons))]
        source = (20 + pick(121)) * carton + pick(carton)
        maximum = (60 + pick(61)) * carton
        dest = pick(maximum + 1)
        inbound = pick(1 + min(12, (maximum - dest) // carton)) * carton
        form = [source, pick(source // 2 + 1), pick(25) * carton,
                dest, inbound, maximum, 1 + pick(5 * carton), carton,
                8 + pick(17), pick(3), 1 + pick(60 * carton), 7 + pick(22), 1]
        ordinary.append(tuple(form))
        for _ in range(8 + pick(7)):
            choice = pick(10)
            if choice < 3:
                form[9] = different(form[9], 0, 2)
            elif choice < 6:
                form[12] = different(form[12], 0, 2)
            elif form[9] == 0:
                form[10] = different(form[10], 1, 60 * carton)
            elif form[9] == 1:
                form[11] = different(form[11], 1, 42)
            else:
                form[2] = different(form[2] // carton, 0, 24) * carton
            ordinary.append(tuple(form))

    adverse = []
    for packing in (0, 1):
        carton = cartons[pick(len(cartons))]
        step = carton if packing else 1
        stock = ((145 + pick(50)) * carton, pick(10 * carton), pick(10 * carton),
                 pick(20 * carton), pick(10) * carton, (150 + pick(40)) * carton,
                 1 + pick(5 * carton), carton, 8 + pick(17))
        start = 1 + pick(20)
        days = 7 + pick(22)
        for quantity in range(start, start + 96):
            adverse.append(stock + (0, quantity * step, days, packing))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
