"""Count tile checks in a synthetic light show preview at 60 frames per second.

The beat grid and the light cue grid have a common beat numbering. For a
clock with rate R in millionths of a beat per minute and initial phase P
in thousandths of a beat, frame x reads P/1000 + x*R/(3600*10**6).
Floor the complete reading once, so a frame just before beat zero is on
beat -1. The light clock begins ahead and runs slower, or vice versa.

Each reference beat adds a bottom row and a right column to a virtual
square mosaic. On every frame with aligned indices the checker inspects
those edges, counting the corner once. A different cue index calls for
checking the entire target square. For side s the additional work is
(s-1)**2 tile checks per panel. The model has no limit on mosaic size.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    divisor = 3600 * 10**6
    beat_rate = rng.randint(96000, 144000) * 1000
    phase = rng.randint(-500, 499)
    direction = rng.choice((-1, 1))
    offset = direction * rng.randint(70, 110)
    drift = direction * rng.randint(2000, 3300)
    scale = divisor // 1000
    left = (beat_rate, phase * scale, divisor)
    right = (beat_rate - drift, (phase + offset) * scale, divisor)

    # The continuous readings cross at offset*scale/drift frames.
    # The joint phase period is divisor/gcd(divisor, beat_rate, drift).
    # Even divisor/3300 exceeds a million frames.
    #
    # Over frames 0 through 999 the separation stays between 0.069 and
    # 0.110 beats. Neither clock advances by as much as 0.041 per frame.
    # At each crossing of an integer by the leading clock the other is
    # still behind. They agree again before the next crossing. The slower
    # rate alone covers more than 26 beats in those 999 steps.
    side = rng.randint(6, 32)  # Reference side length at beat zero.
    panels = rng.randint(1, 8)
    linear = 2 * panels * side
    full = (panels * side * side, 0, linear, 0, 0, panels, 0, 0, 0, 0)
    edges = (linear - panels, 0, 2 * panels, 0, 0, 0, 0, 0, 0, 0)
    return n, left, "!=", right, full, edges


def direct(n, left, rel, right, yes, no):
    """Count sites on one panel frame by frame, then include all copies."""
    if rel != "!=":
        raise ValueError("the full check applies to different indices")
    a, b, d = left
    p, q, r = right
    panels = yes[5]
    initial_side = (no[0] // panels + 1) // 2
    checks = 0
    for x in range(n):
        beat = (a*x + b) // d
        cue = (p*x + q) // r
        side = initial_side + beat
        if beat == cue:
            checks += 2*side - 1
        else:
            checks += side*side
    return panels * checks
