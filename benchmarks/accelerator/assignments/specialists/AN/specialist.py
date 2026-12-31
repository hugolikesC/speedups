"""Skip complete revolutions of a two-bin packing carousel."""


def advance(state, ticks):
    front, back, pieces, seconds = state
    packed = (ticks // 2) * (front + back)
    if ticks & 1:
        packed += front
        front, back = back, front
    return front, back, pieces + packed, seconds + 2 * packed + 5 * ticks
