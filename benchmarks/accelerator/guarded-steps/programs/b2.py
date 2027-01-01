"""How many fixed-duration jobs can a workshop finish with a half shift on Fridays and weekends off?"""


def initial(seed):
    minutes = 23 + seed % 97
    return (seed // 97 % 7, minutes, seed // 679 % minutes, 0)


def step(day, minutes, progress, finished):
    if day < 4:
        progress += 480
    elif day == 4:
        progress += 240
    finished += progress // minutes
    progress = progress % minutes
    day = (day + 1) % 7
    return (day, minutes, progress, finished)


def control(state, ticks):
    day, minutes, progress, finished = state
    weeks, end = divmod(day + ticks, 7)
    # Within a week cumulative work reaches its ceiling after Friday.
    available = 2160 * weeks + min(480 * end, 2160) - min(480 * day, 2160)
    jobs, remainder = divmod(progress + available, minutes)
    return (end, minutes, remainder, finished + jobs)
