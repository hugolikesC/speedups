"""Simulate incubator heater duty, restarts and temperature under varying room conditions."""


def solve(seed, n):
    stream = seed
    heat = seed % 2
    temperature = 37500
    peak = temperature
    starts = 0
    duty = 0
    for i in range(n):
        stream = stream * 48271 % 2147483647
        room = 18000 + stream // 2684354
        if temperature < 37200 and heat == 0:
            heat = 1
            starts += 1
        elif temperature > 37800:
            heat = 0
        duty += heat
        temperature += heat * 550 - (temperature - room) // 64
        if temperature > peak:
            peak = temperature
    return duty, starts, peak, temperature


def control(seed, n):
    on = seed & 1
    t = highest = 37500
    cycles = ticks = 0
    for _ in range(n):
        seed = seed * 48271 % 2147483647
        if on:
            on = t <= 37800
        elif t < 37200:
            cycles += 1
            on = True
        t -= (t - 18000 - seed // 2684354) >> 6
        if on:
            t += 550
            ticks += 1
        if t > highest:
            highest = t
    return ticks, cycles, highest, t
