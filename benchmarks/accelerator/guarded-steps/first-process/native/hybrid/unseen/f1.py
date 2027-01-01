"""How many photo references must a gallery copy as its index expands in blocks of sixteen?"""


def initial(seed):
    slots = 16 * (2 + seed % 61)
    return slots - seed % 9, slots, 0, 0


def step(photos, slots, copies, expansions):
    if photos == slots:
        copies += photos
        slots = (3 * slots + 31) // 32 * 16
        expansions += 1
    photos += 1
    return photos, slots, copies, expansions


def control(state, ticks):
    photos, slots, copies, expansions = state
    target = photos + ticks
    blocks = slots // 16
    while 16 * blocks < target:
        copies += 16 * blocks
        blocks += (blocks + 1) // 2
        expansions += 1
    return target, blocks * 16, copies, expansions
