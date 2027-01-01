"""Estimate wind turbine generation and curtailment with separate gust shutdown and restart speeds."""


def solve(seed, n):
    stream = seed
    wind = 5 + seed % 14
    stopped = 0
    shutdowns = 0
    offline = 0
    energy = 0
    for i in range(n):
        stream = stream * 16807 % 2147483647
        wind += stream % 7 - 3
        if wind > 32:
            wind = 32
        elif wind < 0:
            wind = 0
        if stopped == 0 and wind >= 25:
            stopped = 1
            shutdowns += 1
        elif stopped == 1 and wind <= 18:
            stopped = 0
        if stopped == 1:
            offline += 1
        elif wind >= 12:
            energy += 729
        elif wind > 3:
            speed = wind - 3
            energy += speed * speed * speed
    return energy, offline, shutdowns


def control(seed, n):
    curve = [0] * 4 + [v * v * v for v in range(1, 9)] + [729] * 21
    value = seed
    speed = 5 + seed % 14
    running = True
    produced = down = trips = 0
    for _ in range(n):
        value = 16807 * value % 2147483647
        speed += value % 7 - 3
        if speed < 0:
            speed = 0
        elif speed > 32:
            speed = 32
        if running:
            if speed < 25:
                produced += curve[speed]
                continue
            running = False
            trips += 1
        elif speed <= 18:
            running = True
            produced += curve[speed]
            continue
        down += 1
    return produced, down, trips
