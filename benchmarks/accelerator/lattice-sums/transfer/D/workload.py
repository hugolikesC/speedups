"""Score disagreements when two drifting tick grids digitize pulse times.

A synthetic recorder receives a pulse every 5 to 15 microseconds. Two
timestamp heads independently assign each pulse to a 16 microsecond
tick. Both heads gain a shared 1/4096 tick per pulse relative to nominal
time, plus small individual rate errors. Each clock stores 24 fractional
bits per tick. Dropping those bits rounds toward negative infinity, even
before the time origin. The master starts behind but advances faster.

Each comparison costs one point. A match publishes immediately. A
disagreement sends the pulse for verification through the end of the
tick following the master's tick y. On the output timeline that deadline
is 16*(y+2) microseconds. Charge a priority weight times the cube of the
delay from the nominal pulse time to penalize long waits. The master
starts at most half a tick early and gains on nominal time, so this
delay is positive. The clocks extrapolate without wrapping or resetting.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    unit = 1 << 24
    spacing = rng.choice((5, 7, 9, 11, 13, 15))
    # The common bias moves repeated phases by 1/256 tick per 16 pulses,
    # sampling finer parts of a tick even when the grids nearly coincide.
    common = spacing * (unit // 16) + unit // 4096
    phase = rng.randint(-unit // 2, unit // 2)
    lead = rng.randint(unit // 4, 3 * unit // 8)
    gain = rng.randrange(17, 26, 2)
    loss = rng.randrange(17, 26, 2)
    priority = rng.randint(1, 8)

    # Both odd rates have period 2**24 modulo one tick. Their unrounded
    # order reverses at lead/(gain+loss), always at positive pulse time.
    master = (common + gain, phase, unit)
    checker = (common - loss, phase + lead, unit)
    # Freeze the common bias at the start of each 16-pulse block.
    # Odd spacing gives a complete grid of sixteenths. In the first
    # 1000 pulses the omitted drift is at most 15/4096 + 999*25/2**24
    # < 1/128 tick. Grid phases in [1/8, 1/2) agree, while those in
    # [13/16, 15/16) disagree after including the checker's lead.

    # Expand priority * (32 - spacing*x + 16*y)**3 plus the comparison.
    h, u, v = 32, -spacing, 16
    cube = (h**3, 3*h*h*u, 3*h*h*v, 3*h*u*u, 6*h*u*v, 3*h*v*v,
            u**3, 3*u*u*v, 3*u*v*v, v**3)
    same = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    different = tuple(base + priority * c for base, c in zip(same, cube))
    return n, master, "!=", checker, different, same


def direct(n, left, rel, right, yes, no):
    """Digitize each pulse and charge the delay only on disagreements."""
    if rel != "!=":
        raise ValueError("Expected a tick disagreement test")
    a, b, d = left
    p, q, r = right
    # The master gains less than one microsecond per pulse. The integer
    # part of its rate in microseconds recovers the nominal spacing.
    spacing = 16*a // d
    priority = yes[9] // 16**3
    score = n * no[0]
    for x in range(n):
        y = (a*x + b) // d
        z = (p*x + q) // r
        if y != z:
            delay = 16*(y+2) - spacing*x
            score += priority * delay * delay * delay
    return score
