"""Count visible observation slots and distinct viewing windows for a rotating sky survey."""


def solve(seed, n):
    angle = seed % 1440
    span = 1 + seed // 1440 % 720
    inside = 0
    slots = 0
    windows = 0
    for i in range(n):
        if angle < span:
            slots += 1
            if inside == 0:
                windows += 1
            inside = 1
        else:
            inside = 0
        angle = (angle + 41) % 1440
    return slots, windows


def control(seed, n):
    angle = seed % 1440
    span = 1 + seed // 1440 % 720
    cycles, extra = divmod(n, 1440)
    # A lap visits each angle once. Entry occurs in the first 41 positions.
    slots = cycles * span
    entries = cycles * min(span, 41)
    if n and 41 <= angle < span:
        entries += 1
    for _ in range(extra):
        if angle < span:
            slots += 1
            if angle < 41:
                entries += 1
        angle = (angle + 41) % 1440
    return slots, entries
