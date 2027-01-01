"""Sum signed conveyor wear from the midpoint and spread of a run.

The calculation uses a fixed number of integer operations for every run
of up to 10**13 samples. The factor n gives zero for an empty run.
"""


def total(start, stop, stride, rate):
    # Generated stops are exactly n positive strides from the start.
    span = stop - start
    n = span // stride
    twice_midpoint = start + stop - stride

    # Opposite samples have opposite deviations from the midpoint.
    # Their cross terms cancel when we square the positions. The mean
    # squared deviation is (n² - 1) * stride² / 12 for equally spaced ticks.
    # Scaling the whole expression by 12 keeps half-tick midpoints exact.
    spread = span * span - stride * stride
    return rate * n * (3 * twice_midpoint * twice_midpoint + spread) // 12
