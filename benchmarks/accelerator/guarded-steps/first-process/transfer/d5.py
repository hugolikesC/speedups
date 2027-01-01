"""Which tile does a panoramic camera visit next while surveying an expanding square spiral?"""


def initial(seed):
    radius = 1 + seed % 47
    side = 2 * radius
    y = radius - seed // 47 % side
    index = 4 * radius * (radius - 1) + radius + y
    return radius, y, radius, index


def step(x, y, radius, index):
    if x == radius and y == 0 - radius:
        radius += 1
        x += 1
    elif x == radius and y < radius:
        y += 1
    elif y == radius and x > 0 - radius:
        x -= 1
    elif x == 0 - radius and y > 0 - radius:
        y -= 1
    else:
        x += 1
    index += 1
    return x, y, radius, index


def control(state, ticks):
    from math import isqrt

    index = state[3] + ticks
    radius = (isqrt(index) + 1) // 2
    remaining = 4 * radius * (radius + 1) - index
    if remaining <= 2 * radius:
        x, y = radius - remaining, -radius
    elif remaining <= 4 * radius:
        x, y = -radius, remaining - 3 * radius
    elif remaining <= 6 * radius:
        x, y = remaining - 5 * radius, radius
    else:
        x, y = radius, 7 * radius - remaining
    return x, y, radius, index
