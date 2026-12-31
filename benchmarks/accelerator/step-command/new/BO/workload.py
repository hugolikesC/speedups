"""Place two moving edges of a concert backdrop on a virtual LED canvas."""

from itertools import cycle, islice


def generate(seed, ticks):
    # Integer preset fields select the cue count, motion and starting gap.
    preset = 53131 * abs(seed) + 971
    half = 2 + (preset & 3)
    travel = 1 + ((preset >> 2) & 15)
    if seed < 0:
        travel = -travel
    sway = 1 + ((preset >> 6) & 3)
    strength = 1 + ((preset >> 8) & 7)
    centre = 7680 + ((preset >> 11) & 1023) - 512
    radius = 768 + ((preset >> 21) & 1023)

    # The gap opens in the first phrase and closes in the second.
    # Centre velocity sweeps from slow to fast and back around travel.
    rates = tuple(
        (travel + direction * sway * (2*k - half - 1),
         direction * strength * k * (half + 1 - k))
        for direction in (1, -1) for k in range(1, half + 1)
    )
    state = (centre - radius, centre + radius, rates[0][0], rates[0][1])
    schedule = tuple(
        (
            (1, 0, 1, -1, 0),
            (0, 1, 1, 1, 0),
            (0, 0, 1, 0, new_pan - pan),
            (0, 0, 0, 1, new_spread - spread),
        )
        for (pan, spread), (new_pan, new_spread) in zip(rates, rates[1:] + rates[:1])
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    left, right, pan, spread = state
    for cue in islice(cycle(schedule), ticks):
        left += pan - spread
        right += pan + spread
        pan += cue[2][4]
        spread += cue[3][4]
    return left, right, pan, spread
