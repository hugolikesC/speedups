"""Total the microlitres captured by a simulated metering gate.

A test dispenser releases a dose at each positive whole second. During a
calibration ramp, each dose exceeds the preceding one by a fixed number of
microlitres. The gate's opening and closing cursors move together in integer
microseconds. A dose exactly at opening is excluded and one at closing is
included. The gate stays open for less than a second, so it can catch at
most one dose. Successive gates never overlap.

Flooring each cursor to whole seconds counts the doses released by then.
If the counts differ, the gate catches dose y+1, where y is the count at
opening. The ramp continues without a cap for synthetic long schedules.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    second = 1_000_000
    stride = rng.randint(1_280_000, 1_320_000)
    duration = rng.randint(350_000, 650_000)
    phase = rng.choice((0, second - duration, rng.randrange(second)))
    first = rng.randint(40, 200)
    gain = rng.randint(1, 5)

    # Four consecutive opening phases leave gaps of at most 0.32 seconds
    # around the clock. Both the catch and miss arcs span at least 0.35.
    opening = (stride, phase, second)
    closing = (stride, phase + duration, second)
    caught = (first, 0, gain, 0, 0, 0, 0, 0, 0, 0)
    return n, opening, "<", closing, caught, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Locate the next dose after each opening and check its release time."""
    stride, start, second = left
    end = right[1]
    first, gain = yes[0], yes[2]
    captured = 0
    for x in range(n):
        released = start // second
        if (released + 1) * second <= end:
            captured += first + released * gain
        start += stride
        end += stride
    return captured
