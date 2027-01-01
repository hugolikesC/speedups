"""Trace a level meter with fast attack and slow release and sum its excess above the ceiling."""


def solve(data, seed):
    level = seed % 256
    ceiling = 128 + seed // 256 % 96
    excess = 0
    for x in data:
        if x > level:
            level = (3 * level + x + 2) // 4
        else:
            level = (31 * level + x) // 32
        if level > ceiling:
            excess += level - ceiling
    return level, excess


def control(data, seed):
    meter = seed & 255
    limit = 128 + (seed >> 8) % 96
    over = 0
    for sample in data:
        gap = sample - meter
        meter += (gap + 2) >> 2 if gap > 0 else gap >> 5
        if meter > limit:
            over += meter - limit
    return meter, over
