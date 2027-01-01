"""Integrate clock error over ticks with sparse rate corrections and sync markers."""


def solve(data, seed):
    rate = seed % 3 - 1
    error = 0
    total = 0
    for x in data:
        if x == 253:
            rate = 1
        elif x == 254:
            rate = -1
        elif x == 255:
            error = 0
        error += rate
        total += error
    return error, total


def control(data, seed):
    import re
    delta = seed % 3 - 1
    offset = area = start = 0
    for mark in re.finditer(rb"[\xfd-\xff]", data):
        tick = mark.start()
        span = tick - start
        area += span * offset + delta * (span * (span + 1) // 2)
        offset += span * delta
        code = data[tick]
        if code == 255:
            offset = 0
        else:
            delta = 507 - 2 * code
        start = tick
    span = len(data) - start
    area += span * offset + delta * (span * (span + 1) // 2)
    return offset + span * delta, area
