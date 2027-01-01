"""How much protective film is discarded when a repeating manifest is cut from fixed-length rolls?"""


def initial(seed):
    length = 2400 + seed % 3501
    a = 90 + seed // 7 % 181
    b = 170 + seed // 13 % 211
    c = 240 + seed // 19 % 251
    d = 65 + seed // 31 % 140
    return length, length, a, b, c, d, 1, 0


def step(length, left, a, b, c, d, rolls, waste):
    if left < a:
        waste += left
        rolls += 1
        left = length
    left -= a
    return length, left, b, c, d, a, rolls, waste


def control(state, ticks):
    length, left, a, b, c, d, rolls, waste = state
    lengths = (a, b, c, d)
    block = sum(lengths)
    phase = 0
    seen = {}
    while ticks:
        if left < lengths[phase]:
            # The next full roll depends only on the next of four cuts.
            rolls += 1
            waste += left
            left = length
            if phase in seen:
                before, old_rolls, old_waste = seen[phase]
                period = before - ticks
                copies = (ticks - 1) // period
                rolls += copies * (rolls - old_rolls)
                waste += copies * (waste - old_waste)
                ticks -= copies * period
                seen.clear()
            else:
                seen[phase] = ticks, rolls, waste
        groups = min(left // block, ticks // 4)
        left -= groups * block
        ticks -= groups * 4
        while ticks and left >= lengths[phase]:
            left -= lengths[phase]
            ticks -= 1
            phase = (phase + 1) % 4
    order = lengths[phase:] + lengths[:phase]
    return length, left, *order, rolls, waste
