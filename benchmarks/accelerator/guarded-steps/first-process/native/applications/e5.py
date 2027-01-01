"""How often does a two-sided cumulative sum chart flag drift in the width of milled slots?"""


def initial(seed):
    return seed + 31, seed % 240, 0, 0, 0, 0


def step(source, stage, high, low, wide, narrow):
    source = (source * 69621 + 53) % 2147483629
    error = source % 17 + source // 17 % 17 - 16
    if stage < 60:
        error -= 3
    elif stage >= 180:
        error += 4
    stage = (stage + 1) % 240
    high += error - 2
    low -= error + 2
    if high < 0:
        high = 0
    if low < 0:
        low = 0
    if high >= 45 or low >= 45:
        if high >= 45:
            wide += 1
        else:
            narrow += 1
        high = 0
        low = 0
    return source, stage, high, low, wide, narrow


def control(state, ticks):
    source, stage, high, low, wide, narrow = state
    offsets = (-19, -16, -16, -12)
    for i in range(stage, stage + ticks):
        source = (69621 * source + 53) % 2147483629
        value = source % 17 + source // 17 % 17 + offsets[i // 60 % 4]
        high = max(0, high + value - 2)
        low = max(0, low - value - 2)
        if high >= 45:
            wide += 1
        elif low >= 45:
            narrow += 1
        else:
            continue
        high = low = 0
    return source, (stage + ticks) % 240, high, low, wide, narrow
