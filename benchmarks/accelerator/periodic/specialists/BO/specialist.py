"""Constant-work endpoint and dwell sums for the four-command planar arm."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    ex, ey, x, y, tx, ty = state
    swing = schedule[0]
    s, d = swing[0][-1], swing[1][-1]
    # The doubled shoulder is (s - d, s + d). An eight-tick block adds
    # four copies of that vector to the totals and leaves the pose alone.
    blocks, r = divmod(ticks, 8)
    if r < 3:
        if blocks:
            n = 4 * blocks
            tx += n * (s - d)
            ty += n * (s + d)
        if not r:
            return ex, ey, x, y, tx, ty
        a, b = s - ey, d + ex
        p, q = s - y, d + x
        if r == 1:
            return a, b, p, q, tx + p, ty + q
        # At stop two the forearm has its original direction.
        u, v = a + x - ex, b + y - ey
        return a, b, u, v, tx + p + u, ty + q + v

    cx, cy = s - d, s + d
    if r <= 4:
        # The four-stop sum is twice (doubled shoulder + first tip - elbow).
        # For three stops subtract the reflected fourth tip.
        n = 4 * blocks + r - 2
        tx += n * cx + 2 * (s - y - ex)
        ty += n * cy + 2 * (d + x - ey)
        a, b = cx - ex, cy - ey
        if r == 4:
            return a, b, cx - x, cy - y, tx, ty
        return a, b, a + ey - y, b + x - ex, tx + x, ty + y

    if r == 5:
        # The fifth tip is the reflection of the first tip.
        n = 4 * blocks + 3
        tx += n * cx + s - y - 2 * ex
        ty += n * cy + d + x - 2 * ey
        return ey - d, s - ex, y - d, s - x, tx, ty

    # Subtract the last one or two samples from the next complete block.
    n = 4 * (blocks + 1)
    tx += n * cx - x
    ty += n * cy - y
    p, q = ex + y - ey, ey + ex - x
    if r == 7:
        return ex, ey, p, q, tx, ty
    a, b = ey - d, s - ex
    return a, b, a + ex - x, b + ey - y, tx - p, ty - q
