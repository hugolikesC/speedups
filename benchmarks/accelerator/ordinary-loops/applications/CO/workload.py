"""Budget speech credits for timed announcements on two swim training feeds.

At each cue the lane clocks report elapsed whole seconds. One recording
serves both feeds when they agree. If they disagree, the service charges
extra for the second recording. Clock positions and steps are in nanoseconds.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    second = 10**9
    # The coach sets the cadence in eighths of a second. An odd number
    # of ticks spreads successive cues across all eight parts of a second.
    lane_step = rng.randrange(17, 65, 2) * (second // 8)
    lane_start = rng.randrange(3 * second, 60 * second)
    # The other timer can start ahead or behind and drift in either direction.
    other_start = lane_start + rng.choice((-1, 1)) * rng.randint(350, 500) * 10**6
    other_step = lane_step + rng.choice((-1, 1)) * rng.randint(40, 140)
    base_fee = rng.randint(6, 14)
    extra_fee = rng.randint(2, base_fee - 1)
    return n, lane_start, lane_step, other_start, other_step, second, base_fee, extra_fee


def total(cues, lane_start, lane_step, other_start, other_step, second, base_fee, extra_fee):
    credits = 0
    for cue in range(cues):
        if (
            (lane_step * cue + lane_start) // second
            != (other_step * cue + other_start) // second
        ):
            credits += base_fee + extra_fee
        else:
            credits += base_fee
    return credits


def check(cues, lane_start, lane_step, other_start, other_step, second, base_fee, extra_fee):
    # Measure both clocks from the start of the first clock's current second.
    # A reading at the upper boundary already belongs to the next second.
    elapsed = lane_start % second
    lead = other_start - lane_start
    drift = other_step - lane_step
    second_recordings = 0
    for _ in range(cues):
        if elapsed + lead < 0 or elapsed + lead >= second:
            second_recordings += 1
        elapsed = (elapsed + lane_step) % second
        lead += drift
    return cues * base_fee + second_recordings * extra_fee
