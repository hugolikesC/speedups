"""How often does a room heater start under a day and night schedule with changing outdoor temperatures?"""


def initial(seed):
    return seed % 1440, 16000 + seed % 7200, 18000 + seed % 3100, 0, 0, 0, seed % 65521


def step(minute, air, wall, heater, runtime, starts, weather):
    minute += 1
    if minute == 1440:
        minute = 0
        weather = (weather * 8191 + 373) % 65521
    sun = minute - 360
    if sun < 0 or sun > 720:
        sun = 0
    elif sun > 360:
        sun = 720 - sun
    outdoors = 1000 + weather % 10000 + 20 * sun
    target = 21000 if minute >= 360 and minute < 1320 else 17000
    if air <= target - 300 and heater == 0:
        heater = 1
        starts += 1
    elif air >= target + 300:
        heater = 0
    runtime += heater
    change = (4 * (wall - air) + outdoors - air + 30000 * heater + 64) // 128
    wall += (air - wall + 128) // 256
    air += change
    return minute, air, wall, heater, runtime, starts, weather


def control(state, ticks):
    minute, air, wall, heater, runtime, starts, weather = state
    while ticks:
        # The outdoor baseline changes at midnight. Temperatures use millidegrees.
        if minute == 1439:
            weather = (8191 * weather + 373) % 65521
            minute = -1
        base = 1064 + weather % 10000
        run = min(1439 - minute, ticks)
        for clock in range(minute + 1, minute + 1 + run):
            target = 21000 if 360 <= clock < 1320 else 17000
            if heater:
                if air >= target + 300:
                    heater = 0
            elif air <= target - 300:
                starts += 1
                heater = 1
            runtime += heater
            heat = base + 30000 * heater
            if 360 < clock < 1080:
                heat += 20 * (360 - abs(720 - clock))
            air, wall = ((123 * air + 4 * wall + heat) // 128,
                         (255 * wall + air + 128) // 256)
        minute += run
        ticks -= run
    return minute, air, wall, heater, runtime, starts, weather
