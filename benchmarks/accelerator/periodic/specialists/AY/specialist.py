"""Exact position, velocity and trail sums for the eight-frame moth."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    x, y, vx, vy, sx, sy = state
    a = schedule[0]
    ax, ay = a[2][-1], a[3][-1]
    if ticks == 1:
        vx += ax
        vy += ay
        x += vx
        y += vy
        return x, y, vx, vy, sx + x, sy + y

    # Coasting accounts for the entire starting state, including any drift
    # or trail samples that were present before the first frame.
    triangle = ticks * (ticks + 1) // 2
    sx += ticks * x + triangle * vx
    sy += ticks * y + triangle * vy
    x += ticks * vx
    y += ticks * vy

    b, c = schedule[1], schedule[2]
    bx, by = b[2][-1], b[3][-1]
    cx, cy = c[2][-1], c[3][-1]
    kx = 3 * ax + 2 * bx + cx
    ky = 3 * ay + 2 * by + cy

    # Split the horizon at the nearest wingbeat boundary. The four later
    # impulses are the negatives of a, b, c and d, in that order.
    q, phase = divmod(ticks + 4, 8)
    r = phase - 4
    if q:
        d = schedule[3]
        dx, dy = d[2][-1], d[3][-1]
        hx = ax + bx + cx + dx
        hy = ay + by + cy + dy
        w = 4 * q
        z = 2 * q * (ticks + r - 1)
        x += w * hx
        y += w * hy
        sx += w * kx + z * hx
        sy += w * ky + z * hy

        # Negative residuals remove the last samples of the final wingbeat.
        if r == 0:
            return x, y, vx, vy, sx, sy
        if r == -1:
            return x, y, vx + dx, vy + dy, sx, sy
        if r == -2:
            return x - dx, y - dy, vx + cx + dx, vy + cy + dy, sx, sy
        if r == -3:
            return (x - 2 * dx - cx, y - 2 * dy - cy,
                    vx + hx - ax, vy + hy - ay, sx + dx, sy + dy)
        if r == -4:
            return (x - 3 * dx - 2 * cx - bx, y - 3 * dy - 2 * cy - by,
                    vx + hx, vy + hy, sx + 3 * dx + cx, sy + 3 * dy + cy)

    # Positive residuals add one to three frames by their impulse weights.
    if r == 1:
        return x + ax, y + ay, vx + ax, vy + ay, sx + ax, sy + ay
    if r == 2:
        return (x + 2 * ax + bx, y + 2 * ay + by,
                vx + ax + bx, vy + ay + by, sx + 3 * ax + bx, sy + 3 * ay + by)
    return (x + kx, y + ky, vx + ax + bx + cx, vy + ay + by + cy,
            sx + 6 * ax + 3 * bx + cx, sy + 6 * ay + 3 * by + cy)
