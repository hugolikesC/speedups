"""Count pixel writes for a synthetic animation layer and status badge.

Time is in ticks of 1/3600 second. The display refreshes every step ticks
and the animation supplies a new frame every period ticks. Frame zero is
already loaded, phase ticks old. A refresh interval is open on the left
and closed on the right. Floor division of its endpoint times by period
gives frame numbers z at the start and y at the end. A new frame arriving
exactly at the end is displayed immediately.

Each refresh redraws a small square badge. If y > z it also updates a
square sprite in a separate buffer. To allow for motion since the latest
sample, the sprite update includes one extra pixel on each side per tick
of frame age. Its area in pixels is (side + 2*(end - period*y))**2.
Repeated frames reuse that buffer. This model counts writes, not time.

All rates divide the tick frequency. We choose nonintegral refreshes per
frame so the margin varies. The animation advances between 1/10 and 4/5
of a frame per refresh. Any ten intervals see one to eight arrivals by
subtracting the endpoint floors, so every such block contains both cases.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    refresh = rng.choice((60, 72, 75, 90, 100, 120, 144, 180, 200, 240))
    rates = (24, 25, 30, 36, 40, 45, 48, 50, 60, 72, 75, 80, 90, 100, 120)
    fps = rng.choice(tuple(f for f in rates if 5*f <= 4*refresh and refresh % f))
    step = 3600 // refresh
    period = 3600 // fps
    phase = rng.randrange(period)
    side = rng.choice((24, 32, 48, 64, 96, 128))
    badge = rng.choice((16, 24, 32, 48)) ** 2

    left = (step, phase + step, period)
    right = (step, phase, period)
    # The padded width is k + 2*step*x - 2*period*y.
    k = side + 2*(phase + step)
    yes = (badge + k*k, 4*step*k, -4*period*k,
           4*step*step, -8*step*period, 4*period*period, 0, 0, 0, 0)
    no = (badge, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return n, left, ">", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Advance the frame age once per refresh for the generated schedules."""
    step, first_end, period = left
    assert rel == ">" and right == (step, first_end - step, period)
    age = right[1]
    badge = no[0]
    # The constant term includes the square of the positive width k.
    side = isqrt(yes[0] - badge) - 2*first_end
    writes = n * badge
    for _ in range(n):
        age += step
        if age >= period:
            age -= period  # At most one arrival, including exact equality.
            width = side + 2*age
            writes += width * width
    return writes
