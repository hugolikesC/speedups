"""Compare two-stage media exports by the imbalance in processing time.

An export contains x seconds of animated titles and y seconds of camera
footage. Titles cost more to render, while camera motion takes longer to
encode. The synthetic timings use ten-millisecond ticks. Rendering also
has a fixed setup delay.

Each stage must run long enough to measure and finish within its booking.
The clip must meet a duration window and a file size limit. A queue limits
how far either stage can get ahead of the other. Across the admitted clips
we sum duration times the squared difference in stage times, weighting a
longer sample in proportion to the seconds of material it represents.

On a square with maximum duration N >= 127 for each source, all pairs
between 36% and 64% of N on both axes fit. The duration window excludes
both corners where the two counts are each at most 29% or each at least
71% of N. These squares bound the feasible fraction even after rounding.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    x_max = max(0, width - 1)
    y_max = max(0, height - 1)
    light = rng.randint(8, 15)
    extra = 2*light + rng.randint(-1, 1)
    heavy = light + extra
    setup = rng.randrange(1, extra)

    # Book a duration window as percentages of the longest clip. Give
    # each stage five percentage points of flexibility on either side
    # relative to its own maximum time. Include setup in the render time.
    short, long = rng.randint(30, 32), rng.randint(68, 70)
    shortest = (short*(x_max + y_max) + 99)//100
    longest = long*(x_max + y_max)//100
    render = heavy*x_max + light*y_max + setup
    encode = light*x_max + heavy*y_max
    render_lo = ((short-5)*render + 99)//100 - setup
    render_hi = (long+5)*render//100 - setup
    encode_lo = ((short-5)*encode + 99)//100
    encode_hi = (long+5)*encode//100

    # Queue allowances are fractions of the potential extra work
    # from each type of footage. The signed gap includes setup.
    ahead = extra*x_max*rng.randint(46, 49)//100 - setup
    behind = extra*y_max*rng.randint(46, 49)//100 + setup

    # Estimated bytes per second. An odd title rate makes the storage
    # boundary retain its full denominator of 2**21 in lowest terms.
    camera = 1 << 21
    title = 5*camera//8 + 2*rng.randint(-8192, 8192) + 1
    capacity = (10*long + 12)*(title*x_max + camera*y_max)//1000
    rules = ((-1, -1, -shortest), (1, 1, longest),
             (-heavy, -light, -render_lo), (heavy, light, render_hi),
             (-light, -heavy, -encode_lo), (light, heavy, encode_hi),
             (extra, -extra, ahead), (-extra, extra, behind),
             (title, camera, capacity))

    # (x+y) * (setup + extra*(x-y))²
    a, b, d = setup*setup, 2*setup*extra, extra*extra
    c = (0, a, a, b, 0, -b, d, -d, -d, d)
    return width, height, rules, c


def direct(width, height, rules, c):
    """For each title duration, find the interval of usable camera times."""
    if not width or not height:
        return 0
    shortest, longest = -rules[0][2], rules[1][2]
    heavy, light, render_hi = rules[3]
    render_lo = -rules[2][2]
    encode_lo, encode_hi = -rules[4][2], rules[5][2]
    extra, _, ahead = rules[6]
    lead, lag = ahead//extra, rules[7][2]//extra
    title, camera, capacity = rules[8]
    setup = isqrt(c[1])
    total = 0
    for x in range(width):
        if x > longest or heavy*x > render_hi or title*x > capacity:
            break
        lo = max(shortest-x, x-lead, (render_lo-heavy*x+light-1)//light,
                 (encode_lo-light*x+heavy-1)//heavy)
        hi = min(longest-x, x+lag, (render_hi-heavy*x)//light,
                 (encode_hi-light*x)//heavy, (capacity-title*x)//camera)
        if lo > hi or lo >= height:
            continue
        initial = setup + extra*x
        for y in range(height):
            if y > hi:
                break
            if y >= lo:
                gap = initial - extra*y
                total += (x+y)*gap*gap
    return total
