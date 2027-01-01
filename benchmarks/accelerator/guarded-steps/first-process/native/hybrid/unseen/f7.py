"""How often is a vocabulary card reviewed when good recall lengthens its interval and a lapse resets it?"""


def initial(seed):
    return seed + 1, 1 + seed % 5, 5 + seed % 9, 0, 0


def step(stream, due, spacing, reviews, lapses):
    due -= 1
    if due == 0:
        reviews += 1
        stream = stream * 48271 % 2147483647
        grade = stream % 23
        if grade < 3:
            lapses += 1
            spacing = 1
        elif grade < 8:
            spacing += 1
        else:
            spacing += (spacing + 1) // 2
        if spacing > 180:
            spacing = 180
        due = spacing
    return stream, due, spacing, reviews, lapses


def control(state, ticks):
    stream, due, spacing, reviews, lapses = state
    while ticks >= due:
        ticks -= due
        reviews += 1
        stream = stream * 48271 % 2147483647
        grade = stream % 23
        if grade < 3:
            spacing = 1
            lapses += 1
        elif spacing < 180:
            spacing = spacing + 1 if grade < 8 else min(180, (3 * spacing + 1) // 2)
        due = spacing
    return stream, due - ticks, spacing, reviews, lapses
