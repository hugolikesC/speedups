"""Measure loading delays against the target dispatch cadence.

One loading slot lasts eight planning units. Two forecasts give the arrival
time of each load and the cut-off time for its regular crew, in fractional
slots relative to the opening bell. Floor both times to slot numbers, even
for staging before the bell. The crew accepts the entire cut-off slot.

Ordinary loading finishes at the end of the arrival slot. A late load uses
a backup crew and finishes a fixed number of slots later. The first target
finish is the end of slot zero, with subsequent targets spaced by the
planned cadence. Measure each finish error in planning units and add its
square. The synthetic model ignores competition between loads.
"""

from random import Random


def _weights(cadence, delay):
    # The common first target cancels, leaving (8*y + delay - cadence*x)^2.
    return (delay * delay, -2 * cadence * delay, 16 * delay,
            cadence * cadence, -16 * cadence, 64, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    cadence = rng.choice((9, 11, 13, 15))
    delay = 8 * rng.randint(1, 3)
    scale = 1 << 22
    pace = cadence * (scale // 8) + rng.randrange(-31, 32, 2)
    phase = rng.randint(-scale // 2, scale // 2)
    lead = rng.choice((3, 4)) * (scale // 8)
    drift = rng.randrange(17, 26, 2)

    # The cut-off starts earlier but advances faster. Each rate has an
    # odd numerator, so its fractional period is its entire denominator.
    arrivals = (pace, phase, scale)
    cutoffs = (2 * pace + drift, 2 * (phase - lead), 2 * scale)

    # Eight consecutive arrivals visit every eighth of a slot up to a
    # common rotation and a perturbation below 0.00006 slots. In the first
    # thousand loads the two clocks differ by 0.37 to 0.50 slots.
    return n, arrivals, ">", cutoffs, _weights(cadence, delay), _weights(cadence, 0)


def direct(n, left, rel, right, yes, no):
    """Compare the two slot assignments and total the squared finish errors."""
    step, arrival, scale = left
    cutoff_step, cutoff, resolution = right
    cadence = -no[4] // 16
    delay = yes[2] // 16
    target = 8
    score = 0
    for x in range(n):
        slot = arrival // scale
        finish = 8 * (slot + 1)
        if slot > cutoff // resolution:
            finish += delay
        error = finish - target
        score += error * error
        target += cadence
        arrival += step
        cutoff += cutoff_step
    return score
