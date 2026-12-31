"""Marker positions for a silent three-lane drum pattern preview."""

from itertools import cycle
from random import Random


def generate(seed, ticks):
    """Build the initial marker pairs and the visual grid independently of ticks."""
    draw = Random(seed).getrandbits
    head = 8 * (240 + draw(6))
    spacing = 8 * (15 + draw(4))
    swing = 1 + draw(4)
    slots = 6 + 2 * draw(1)

    state = []
    for _ in range(3):
        latest = head - 16 - draw(7)
        state.extend((latest, latest - 90 - draw(8)))

    # Each lane has its own selected cells. Include at least one per lane.
    selections = (draw(slots) & draw(slots), draw(slots), draw(slots) | draw(slots))
    masks = tuple(bits or (1 << draw(2)) for bits in selections)
    schedule = []
    for cell in range(slots):
        shift = -(spacing + swing)
        swing = -swing
        rows = []
        for lane, mask in enumerate(masks):
            first = 2 * lane
            newest = [0] * 7
            older = [0] * 7
            older[-1] = shift
            if mask & (1 << cell):
                newest[-1] = head + draw(4) - 8
                older[first] = 1
            else:
                newest[first] = 1
                newest[-1] = shift
                older[first + 1] = 1
            rows.extend((tuple(newest), tuple(older)))
        schedule.append(tuple(rows))
    return tuple(state), tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Scroll the two most recent visual markers in each lane one cell at a time."""
    if not ticks:
        return state
    a, previous_a, b, previous_b, c, previous_c = state
    cells = cycle(tuple(
        (step[1][-1], None if step[0][0] else step[0][-1],
         None if step[2][2] else step[2][-1], None if step[4][4] else step[4][-1])
        for step in schedule
    ))
    for _ in range(ticks):
        shift, mark_a, mark_b, mark_c = next(cells)
        if mark_a is None:
            a += shift
            previous_a += shift
        else:
            a, previous_a = mark_a, a + shift
        if mark_b is None:
            b += shift
            previous_b += shift
        else:
            b, previous_b = mark_b, b + shift
        if mark_c is None:
            c += shift
            previous_c += shift
        else:
            c, previous_c = mark_c, c + shift
    return a, previous_a, b, previous_b, c, previous_c
