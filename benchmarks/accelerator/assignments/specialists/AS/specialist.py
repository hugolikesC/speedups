"""Advance both lamps using one translation and at most a partial turn."""


def advance(state, ticks):
    x, y, travel, sx, sy, wx, wy = state
    shift = ticks * travel
    end = x + shift
    turn = ticks % 4
    if turn == 0:
        return end, y, travel, sx + shift, sy, wx + shift, wy

    # Expand the rotated offsets around the new hub. Both lamps use the
    # same constants because both saw the original hub before it moved.
    if turn == 1:
        a, b = end + y, y - x
        return end, y, travel, a - sy, b + sx, a - wy, b + wx
    if turn == 2:
        a, b = end + x, y + y
        return end, y, travel, a - sx, b - sy, a - wx, b - wy
    a, b = end - y, y + x
    return end, y, travel, a + sy, b - sx, a + wy, b - wx
