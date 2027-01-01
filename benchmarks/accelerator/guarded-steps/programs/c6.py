"""How many scoring strips does an arcade ball hit as angled end bumpers redirect it?"""


def initial(seed):
    x = seed % 1920
    y = seed // 17 % 1080
    vx = 7 + seed % 19
    vy = 3 + seed // 23 % 17
    if seed % 2 == 0:
        vx = 0 - vx
    if seed % 3 == 0:
        vy = 0 - vy
    return x, y, vx, vy, 0, 0


def step(x, y, vx, vy, hits, misses):
    x += vx
    y += vy
    if y < 0:
        y = 0 - y
        vy = 0 - vy
    elif y > 1079:
        y = 2158 - y
        vy = 0 - vy
    if x < 0 or x > 1919:
        x = 0 - x if x < 0 else 3838 - x
        vx = 0 - vx
        if y % 270 < 80:
            hits += 1
        else:
            misses += 1
        if vy > 0:
            vy = 3 + (vy + y // 24) % 17
        else:
            vy = 0 - (3 + (y // 24 - vy) % 17)
    return x, y, vx, vy, hits, misses


def control(state, ticks):
    x, y, vx, vy, hits, misses = state
    while ticks:
        # Skip to the next end bumper. Fold the vertical motion into the lane.
        to_end = 1 + ((1919 - x) // vx if vx > 0 else x // -vx)
        run = min(ticks, to_end)
        ticks -= run
        x += run * vx
        speed = abs(vy)
        offset = ((y if vy > 0 else -y) + run * speed) % 2158
        y = min(offset, 2158 - offset)
        up = 0 < offset <= 1079
        if run == to_end:
            x = -x if vx < 0 else 3838 - x
            vx = -vx
            if y % 270 < 80:
                hits += 1
            else:
                misses += 1
            speed = 3 + (speed + y // 24) % 17
        vy = speed if up else -speed
    return x, y, vx, vy, hits, misses
