"""Measure total ascent, descent and direction changes along a height profile with flat sections."""


def solve(data, seed):
    previous = seed % 256
    direction = 0
    ascent = 0
    descent = 0
    turns = 0
    for x in data:
        if x > previous:
            ascent += x - previous
            if direction < 0:
                turns += 1
            direction = 1
        elif x < previous:
            descent += previous - x
            if direction > 0:
                turns += 1
            direction = -1
        previous = x
    return ascent, descent, turns


def control(data, seed):
    start = last = seed % 256
    travel = slope = turns = 0
    for level in data:
        delta = level - last
        if delta:
            if slope * delta < 0:
                turns += 1
            travel += abs(delta)
            slope = delta
            last = level
    up = (travel + last - start) // 2
    return up, travel - up, turns
