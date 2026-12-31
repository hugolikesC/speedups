"""Constant-work endpoint calculation for the four-cue dolly schedule."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    x, y, vx, vy = state
    first, second, _, _ = schedule
    a = first[0][2]
    px, py = first[2][4], first[3][4]

    if ticks > 1:
        b = second[0][2]
        qx, qy = second[2][4], second[3][4]
        mx, my = vx + px + qx, vy + py + qy
        half = a + b
        laps, phase = divmod(ticks, 4)

        # Opposite ramps have the same duration and opposite changes.
        # The average velocity over a lap is halfway between v and m.
        if phase == 3:
            laps += 1
        if laps:
            span = laps * half
            x += span * (vx + mx)
            y += span * (vy + my)

        if phase == 0:
            return x, y, vx, vy
        if phase == 3:
            # Back up from the next boundary by the fourth ramp alone.
            return (x - b*vx - second[0][4], y - b*vy - second[1][4],
                    vx + qx, vy + qy)
        if phase == 2:
            return (x + half*vx + b*px + first[0][4] + second[0][4],
                    y + half*vy + b*py + first[1][4] + second[1][4],
                    mx, my)

    return (x + a*vx + first[0][4], y + a*vy + first[1][4],
            vx + px, vy + py)
