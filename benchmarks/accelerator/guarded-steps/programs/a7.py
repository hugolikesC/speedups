"""How many layers of wire fit on a growing spool after a fixed length has been fed?"""


def initial(seed):
    circumference = 145 + seed % 67
    width = 9 + seed % 28
    return seed % circumference, seed % width, circumference, width, 25 + seed % 25, 0


def step(offset, lane, circumference, width, feed, layers):
    offset += feed
    if offset >= circumference:
        offset -= circumference
        lane += 1
        if lane == width:
            lane = 0
            layers += 1
            circumference += 6
    return offset, lane, circumference, width, feed, layers


def control(state, ticks):
    from math import isqrt
    offset, lane, circumference, width, feed, layers = state
    length = offset + lane * circumference + ticks * feed
    # Completing m layers consumes width * m * (circumference + 3*(m-1)).
    base = circumference - 3
    completed = (isqrt(base * base + 12 * (length // width)) - base) // 6
    length -= width * completed * (base + 3 * completed)
    circumference += 6 * completed
    lane, offset = divmod(length, circumference)
    return offset, lane, circumference, width, feed, layers + completed
