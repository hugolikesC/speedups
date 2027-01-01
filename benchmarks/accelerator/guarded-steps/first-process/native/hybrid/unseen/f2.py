"""What does a commuter pay when timed transfers and daily and weekly fare caps overlap?"""


def initial(seed):
    return seed + 1, seed % 1440, seed % 7, 0, 0, 0, 0, 0


def step(stream, minute, day, valid, daily, weekly, charged, free):
    stream = (1664525 * stream + 1013904223) % 4294967296
    gap = 9 + stream % 295
    minute += gap
    if minute >= 1440:
        minute -= 1440
        daily = 0
        day += 1
        if day == 7:
            day = 0
            weekly = 0
    valid -= gap
    fare = 0
    if valid <= 0:
        valid = 90
        fare = 225 + 50 * (stream // 512 % 3)
        if fare + daily > 850:
            fare = 850 - daily
        if fare + weekly > 3650:
            fare = 3650 - weekly
    if fare == 0:
        free += 1
    charged += fare
    daily += fare
    weekly += fare
    return stream, minute, day, valid, daily, weekly, charged, free


def control(state, ticks):
    stream, minute, day, valid, daily, weekly, charged, free = state
    for _ in range(ticks):
        stream = (1664525 * stream + 1013904223) % 4294967296
        gap = stream % 295 + 9
        minute += gap
        if minute >= 1440:
            minute -= 1440
            daily = 0
            day = (day + 1) % 7
            if not day:
                weekly = 0
        if valid > gap:
            valid -= gap
            free += 1
            continue
        valid = 90
        fare = min(850 - daily, 3650 - weekly, 225 + 50 * (stream // 512 % 3))
        daily += fare
        weekly += fare
        charged += fare
        if not fare:
            free += 1
    return stream, minute, day, valid, daily, weekly, charged, free
