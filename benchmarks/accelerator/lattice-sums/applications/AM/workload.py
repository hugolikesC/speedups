"""Score late source-sample changes during a toy sequencer's fade-in.

At each output tick the player holds the most recent source sample. Source
positions are measured in units of 1/d sample, using the reduced ratio of
the two rates in Hz. Both indices round down. Index zero is local to the
test window, so the tick just before it can have relative index -1.

When a new sample becomes available, charge the squared delay from its
boundary to the first output tick that uses it. Repeats add nothing. The
linear power ramp gives more weight to later errors. Before resampling it
advances with each source sample. After resampling it advances with each
output tick. Keep the unnormalized integer sum in squared sub-sample units.
"""

from math import gcd
from random import Random


def generate(seed, n):
    rng = Random(seed)
    source, output = rng.choice((
        (8000, 44100), (11025, 24000), (12000, 16000), (16000, 44100),
        (24000, 44100), (32000, 44100), (32000, 48000), (44100, 48000),
    ))
    divisor = gcd(source, output)
    a, d = source // divisor, output // divisor
    b = rng.randrange(d)
    # Less than one sample elapses. Crossing means the current index
    # exceeds the preceding index, including exact hits on the right.
    # In 1000 ticks the number of crossings differs from 1000*a/d by
    # less than one. Either crossings or repeats are isolated, since
    # two ticks span either less than one sample or more than one.
    left = (a, b, d)
    right = (a, b-a, d)

    # Delay in grid units is a*x + b - d*y. Expand its square times
    # the appropriate one-based position to obtain the cubic weights.
    if rng.randrange(2):
        # Source ramp, weight y+1.
        yes = (b*b, 2*a*b, b*(b-2*d), a*a, 2*a*(b-d), d*(d-2*b),
               0, a*a, -2*a*d, d*d)
    else:
        # Output ramp, weight x+1.
        yes = (b*b, b*(b+2*a), -2*b*d, a*(a+2*b), -2*d*(a+b), d*d,
               a*a, -2*a*d, d*d, 0)
    return n, left, ">", right, yes, (0,)*10


def direct(n, left, rel, right, yes, no):
    """Advance the source pointer and score each newly selected sample."""
    advance, position, scale = left
    previous = right[1] // right[2]
    source_ramp = yes[9] != 0  # Only the source ramp has a y cubed term.
    loss = 0
    for x in range(n):
        index, delay = divmod(position, scale)
        if index > previous:
            weight = index + 1 if source_ramp else x + 1
            loss += weight * delay * delay
        previous = index
        position += advance
    return loss
