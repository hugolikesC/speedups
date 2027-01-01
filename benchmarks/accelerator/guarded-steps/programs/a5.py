"""Where does an ideal ray land after reflecting inside a rectangular optical cavity?"""


def initial(seed):
    vx = 49 + seed % 73
    vy = 31 + (seed // 3) % 65
    return (1 + seed % 996, 1 + seed % 612, -vx if seed % 2 else vx,
            -vy if seed % 3 else vy, 0, 0)


def step(x, y, vx, vy, side_hits, end_hits):
    x += vx
    y += vy
    if x <= 0:
        x = 0 - x
        vx = 0 - vx
        side_hits += 1
    elif x >= 997:
        x = 1994 - x
        vx = 0 - vx
        side_hits += 1
    if y <= 0:
        y = 0 - y
        vy = 0 - vy
        end_hits += 1
    elif y >= 613:
        y = 1226 - y
        vy = 0 - vy
        end_hits += 1
    return x, y, vx, vy, side_hits, end_hits


def _unfold(x, v, width, ticks):
    # A reflected path is straight in successive mirrored copies.
    speed = abs(v)
    start = x if v > 0 else 2 * width - x
    cell, offset = divmod(start + ticks * speed, width)
    hits = cell - start // width
    if cell % 2:
        return width - offset, -speed, hits
    return offset, speed, hits


def control(state, ticks):
    x, y, vx, vy, side_hits, end_hits = state
    x, vx, sides = _unfold(x, vx, 997, ticks)
    y, vy, ends = _unfold(y, vy, 613, ticks)
    return x, y, vx, vy, side_hits + sides, end_hits + ends
