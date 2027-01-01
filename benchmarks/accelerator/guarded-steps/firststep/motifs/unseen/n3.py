"""Recover elapsed time and signed area from packed pressure changes and hold durations."""


def solve(data, seed):
    pressure = seed % 201 - 100
    elapsed = 0
    area = 0
    for x in data:
        pressure += x // 16 - 8
        duration = x % 16 + 1
        elapsed += duration
        area += pressure * duration
    return elapsed, area


def control(data, seed):
    from itertools import accumulate, repeat
    from operator import mul, sub
    high = data.translate(bytes(i >> 4 for i in range(256)))
    times = data.translate(bytes((i & 15) + 1 for i in range(256)))
    levels = accumulate(map(sub, high, repeat(8)), initial=seed % 201 - 100)
    next(levels)
    return sum(times), sum(map(mul, times, levels))
