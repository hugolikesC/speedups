"""Find the largest sensor jump and first one-based location, or zeros for a flat signal."""


def solve(data, seed):
    previous = seed % 256
    largest = 0
    location = 0
    index = 0
    for x in data:
        if largest < 255:
            index += 1
            gap = x - previous
            if gap < 0:
                gap = -gap
            if gap > largest:
                largest = gap
                location = index
            previous = x
    return largest, location


def control(data, seed):
    prior = seed & 255
    if not data:
        return 0, 0
    if abs(data[0] - prior) == 255:
        return 255, 1
    rise = data.find(b"\x00\xff")
    fall = data.find(b"\xff\x00", 0, rise + 1 if rise >= 0 else len(data))
    if fall >= 0:
        return 255, fall + 2
    if rise >= 0:
        return 255, rise + 2
    best = position = 0
    for i, value in enumerate(data, 1):
        diff = abs(value - prior)
        if diff > best:
            best, position = diff, i
        prior = value
    return best, position
