"""How far does a read head travel and how often does it reverse direction when repeated positions mean a pause?"""


def solve(data, seed):
    last = seed % 256
    direction = 0
    travel = 0
    reversals = 0
    for x in data:
        if x > last:
            travel += x - last
            if direction == -1:
                reversals += 1
            direction = 1
        elif x < last:
            travel += last - x
            if direction == 1:
                reversals += 1
            direction = -1
        last = x
    return travel, reversals


def control(data, seed):
    previous = seed % 256
    motion = distance = turns = 0
    for position in data:
        difference = position - previous
        if difference:
            distance += abs(difference)
            if difference * motion < 0:
                turns += 1
            motion = difference
            previous = position
    return distance, turns
