"""Dispatch batches of totes from either end of three staging lanes."""

from random import Random


def generate(seed, ticks):
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        raise ValueError("ticks outside the supported range")
    draw = Random(seed).getrandbits
    west_gap, east_gap = 6 + draw(3), 8 + draw(3)
    state = (4 + draw(5), 4 + draw(5), 4 + draw(5), 0, 0, 0, 0)

    # Four loading appointments. The longest takes three or four batches,
    # so every batch clears even if the other appointments reverse the line.
    busy, other = ("W", "E") if draw(1) else ("E", "W")
    order = (busy * (3 + draw(1)) + other * (1 + draw(1))
             + busy * (1 + draw(1)) + other * (1 + draw(1)))
    start = draw(2)
    order = order[start:] + order[:start]

    schedule = []
    for dock in order:
        w = int(dock == "W")
        e = 1 - w
        batch = 4 + draw(5)
        minutes = 3 + draw(3)
        # Each departure shifts both remaining batches toward its dock.
        # The new batch enters at the opposite end after the shift.
        schedule.append((
            (0, w, 0, 0, 0, 0, 0, e * batch),
            (e, 0, w, 0, 0, 0, 0, 0),
            (0, e, 0, 0, 0, 0, 0, w * batch),
            (w, 0, 0, 1, 0, 0, 0, 0),
            (0, 0, e, 0, 1, 0, 0, 0),
            (e * west_gap, w * west_gap + e * east_gap, w * east_gap, 0, 0, 1, 0, 0),
            (minutes, minutes, minutes, 0, 0, 0, 1, 0),
        ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    west, centre, east, out_west, out_east, movement, dwell = state
    period = len(schedule)
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        dwell += (west + centre + east) * step[6][0]
        gaps = step[5]
        if step[3][0]:
            out_west += west
            movement += centre * gaps[1] + east * gaps[2]
            west, centre, east = centre, east, step[2][-1]
        else:
            out_east += east
            movement += west * gaps[0] + centre * gaps[1]
            west, centre, east = step[0][-1], west, centre
        phase += 1
        if phase == period:
            phase = 0
    return west, centre, east, out_west, out_east, movement, dwell
