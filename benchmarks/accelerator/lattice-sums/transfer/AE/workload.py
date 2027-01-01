"""Score a synthetic instrument against a descending voltage reference.

Each sample compares two negative voltages. The instrument starts slightly
above the reference, but excess gain makes it fall faster. Both displays
round down to whole millivolts. For example, -2.001 mV displays as -3,
while -2.000 mV displays as -2. The test has no clipping or saturation.

The score is the sum of the absolute reference codes at samples where the
displays disagree, in millivolt-samples. This weights disagreements near
the high-magnitude end of the sweep more heavily. The code y is always
negative, so each disagreement contributes -y regardless of which display
is higher. Agreement contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    unit = 1 << 22  # fixed-point ticks per millivolt
    start = -rng.randint(2, 32) * unit
    drop = rng.randrange(unit // 8 + 1, 3 * unit // 16, 2)
    bias = rng.randint(unit // 4, 3 * unit // 8)
    extra = rng.randrange(12, 21, 2)

    # Both drops are odd, so each fractional trace has period 2**22.
    # The gap bias - extra*x crosses zero at a positive sample coordinate.
    reference = (-drop, start, unit)
    instrument = (-drop - extra, start + bias, unit)

    # During the first 1,000 samples the gap exceeds one reference step
    # and is at most 3/8 mV. Each full mV traversed includes a disagreement
    # just below the top boundary and agreement near the bottom boundary.
    mismatch = (0, 0, -1, 0, 0, 0, 0, 0, 0, 0)
    return n, reference, "!=", instrument, mismatch, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Advance the two voltages in ticks, comparing their integer displays."""
    step, reference, unit = left
    probe_step, probe, probe_unit = right
    score = 0
    for _ in range(n):
        code = reference // unit
        if code != probe // probe_unit:
            score -= code
        reference += step
        probe += probe_step
    return score
