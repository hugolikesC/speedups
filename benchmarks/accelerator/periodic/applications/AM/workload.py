"""A repeating grain and premix feed line. All six quantities are in grams."""

from random import Random


def _schedule(grain, premix):
    # Each column transfers one old inventory to exactly one destination.
    # New deliveries enter the upper bins only after the gate movements.
    def stroke(phase):
        meter = phase == 1
        empty = phase == 2
        return (
            (0, 0, 0, 0, 0, 0, grain[phase]),
            (1, 0, 0, 0, 0, 0, 0),
            (0, 0, int(not meter), 0, 0, 0, premix[phase]),
            (0, 0, int(meter), int(not meter), 0, 0, 0),
            (0, 1, 0, int(meter), int(not empty), 0, 0),
            (0, 0, 0, 0, int(empty), 1, 0),
        )

    return stroke(0), stroke(1), stroke(2)


def generate(seed, ticks):
    draw = Random(seed).getrandbits
    # Recipe doses vary slightly from stroke to stroke. The line starts
    # with material left from a preceding run under a different setting.
    bulk = 7500 + draw(11)
    additive = 90 + draw(6)
    grain = tuple(bulk + draw(8) for _ in range(3))
    premix = tuple(additive + draw(4) for _ in range(3))
    state = (7000 + draw(11), 7000 + draw(11),
             160 + draw(7), 260 + draw(8),
             7000 + draw(11), 50000 + draw(19))
    return state, _schedule(grain, premix), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    a, b, c = schedule
    ga, gb, gc = a[0][-1], b[0][-1], c[0][-1]
    pa, pb, pc = a[2][-1], b[2][-1], c[2][-1]
    grain, pan, premix, cup, common, packed = state
    cycles, tail = divmod(ticks, 3)
    for _ in range(cycles):
        grain, pan, premix, common = ga, grain, premix + pa, common + pan
        grain, pan, premix, cup, common = gb, grain, pb, premix, common + pan + cup
        grain, pan, premix, common, packed = gc, grain, premix + pc, pan, packed + common
    if tail:
        grain, pan, premix, common = ga, grain, premix + pa, common + pan
    if tail == 2:
        grain, pan, premix, cup, common = gb, grain, pb, premix, common + pan + cup
    return grain, pan, premix, cup, common, packed
