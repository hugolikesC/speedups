"""Sum fixed-point gain corrections without stepping through the log."""


def total(start, stop, stride, trigger_correction, drift):
    # The number of samples is the ceiling of (stop - start) / stride,
    # clamped at zero. Negating a floor gives that ceiling for either sign.
    count = -((start - stop) // stride)
    if count <= 0:
        return 0

    # Sample j has the initial correction plus j identical increments.
    # The indices sum to count choose two. The number of integer operations
    # stays constant even for a selection of 10**13 samples.
    initial = trigger_correction + drift * start
    increment = drift * stride
    return count * initial + (count * (count - 1) // 2) * increment
