"""How much time does a travelling inspector spend waiting for connections on a clock-face timetable?"""


def solve(seed, n):
    stream = seed
    interval = 7 + seed % 11
    clock = seed // 11 % 60
    waits = 0
    missed = 0
    worst = 0
    for stop in range(n):
        stream = stream * 16807 % 2147483647
        clock += 3 + stream % 29
        walk = 2 + stream // 29 % 4
        gap = (-clock) % interval
        if gap < walk:
            gap += interval
            missed += 1
        waits += gap - walk
        if gap - walk > worst:
            worst = gap - walk
        clock += gap + 12 + stream // 116 % 35
    return clock, waits, missed, worst


def control(seed, n):
    stream = seed
    period = 7 + seed % 11
    now = seed // 11 % 60
    idle = passed = peak = 0
    for _ in range(n):
        stream = stream * 16807 % 2147483647
        transfer = stream // 29 % 4 + 2
        ready = now + stream % 29 + 3 + transfer
        departure = (ready + period - 1) // period * period
        wait = departure - ready
        if wait + transfer >= period:
            passed += 1
        idle += wait
        if wait > peak:
            peak = wait
        now = departure + 12 + stream // 116 % 35
    return now, idle, passed, peak
