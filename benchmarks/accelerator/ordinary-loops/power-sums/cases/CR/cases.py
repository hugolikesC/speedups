"""Probe control flow on negative ticks near a large calibration offset.

The full ninth powers cancel on symmetric sweeps. A flagged tick may
end the sum before its charge, end it just after, or omit only that tick.
An off-stride flag changes nothing. On the grid, each row starts again
after the previous row's break.
"""


def sweep(start, stop, step, zero):
    return sum(((tick - zero)**3)**3 for tick in range(start, stop, step))


def stop_before(start, stop, step, zero, flag):
    score = 0
    for tick in range(start, stop, step):
        if tick == flag:
            break
        score += ((tick - zero)**3)**3
    return score


def stop_after(start, stop, step, zero, flag):
    score = 0
    for tick in range(start, stop, step):
        score += ((tick - zero)**3)**3
        if tick == flag:
            return score
    return score


def skip_one(start, stop, step, zero, flag):
    score = 0
    for tick in range(start, stop, step):
        if tick == flag:
            continue
        score += ((tick - zero)**3)**3
    return score


def panel(rows, start, stop, zero):
    score = 0
    for row in range(rows):
        for tick in range(start, stop):
            cube = (tick - zero + row)**3
            score += (cube**2)**2
    return score


def partial_panel(rows, start, stop, zero):
    score = 0
    for row in range(rows):
        for tick in range(start, stop):
            if tick == zero + row:
                break
            cube = (tick - zero + row)**3
            score += (cube**2)**2
    return score


def cases():
    zero = -10**15 + 5000
    rows = []
    for start, stop, step, flag in (
        (-2000, 2005, 5, 35),
        (2000, -2005, -5, -45),
        (-960, 965, 5, 1),
        (-15, 20, 5, -15),
    ):
        args = (zero + start, zero + stop, step, zero)
        rows.append((sweep, args, {}))
        rows.append((stop_before, args, {"flag": zero + flag}))
        rows.append((stop_after, args, {"flag": zero + flag}))
        rows.append((skip_one, args, {"flag": zero + flag}))
    for args in ((19, zero - 20, zero + 21, zero), (3, zero + 1, zero + 2, zero)):
        rows.append((panel, args, {}))
        rows.append((partial_panel, args, {}))
    return rows
