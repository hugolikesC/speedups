"""Count seconds of agreement between two twelve-mark clocks.

Let a <= b be the tick intervals. In the coordinate u = t - a*(t//b),
the hands agree precisely when u modulo 12a is less than a. Each tick j
of the slower clock rewinds u by a, replaying [j*(b-a), j*(b-a)+a).
The overlap of that interval with the matching marks is a triangular
function of its start. Sum these triangles by interchanging the sample
points and the triangle centers, reducing the period at least by half
on each pass. No table of ticks or seconds is needed.
"""


def _tail(height, step):
    """Sum the positive terms height-step, height-2*step, ..."""
    k = height // step
    return k * (2 * height - (k + 1) * step) // 2


def total(n, left_interval, right_interval):
    if n <= 0:
        return 0
    a, b = left_interval, right_interval
    if a > b:
        a, b = b, a
    if a == b or n <= a:
        return n

    count = n // b
    period = 12 * a
    laps, end = divmod(n - a * count, period)
    matches = laps * a + min(end, a)

    radius = a
    step = b - a
    # Remaining sum at samples j*step for j = 1..count is the positive
    # part of radius minus the distance to the nearest period multiple.
    while count and radius:
        step %= period
        if not step:
            return matches + count * radius
        if 2 * step > period:
            step = period - step

        # Count complete triangles centered at period, 2*period, ...
        # Include the right half of the triangle at zero and correct the
        # last triangle cut by the end of the sample range.
        count, end = divmod(count * step, period)
        matches += _tail(radius, step)
        if end < radius:
            matches -= _tail(radius - end, step)
        elif end > period - radius:
            height = end + radius - period
            matches += height + _tail(height, step)
        if not count:
            break

        # A complete triangle at c counts pairs from range(radius) with
        # difference c modulo step. Each residue occurs q times, with one
        # consecutive block having one extra or one fewer. Its self-overlap
        # is a smaller triangle of radius |radius - q*step| modulo step.
        q = (radius + step // 2) // step
        matches += count * q * (2 * radius - q * step)
        radius = abs(radius - q * step)
        period, step = step, period

    return matches
