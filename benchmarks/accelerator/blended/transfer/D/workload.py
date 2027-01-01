"""Score drift below a target during a synthetic cooling ramp.

Each sample is a signed offset from the target in integer instrument
counts. A research logger switches from wide range to fine gain at a
scheduled sample. Both modes report the same units. Some fine ranges
clip at a known negative limit.

For each below-target reading, subtract the mode's assumed noise power
from the squared error and keep only positive excesses. Their sum in
squared counts scores the whole trace. A short ramp can end while the
instrument still reads above target, giving a score of zero.
"""

from random import Random


def _excess(power):
    # Noise power need not be a perfect square. Equality scores zero.
    return ("if", "y", ">", 1, 0, -power, ("-", ("*", "y", "y"), power), 0)


def generate(seed, n):
    rng = Random(seed)
    warm = rng.randint(8, 16)
    span = rng.randint(62, 80)
    step = rng.randint(1, 3)
    # Approximate a fixed drop across the trace, keeping sub-count
    # steps even for short runs. The initial phase is below one count.
    # Thus d <= ceil(3 * 10**15 / 62) and b < 17*d.
    d = max(step + 1, (step * n + span - 1) // span)
    b = warm * d + rng.randrange(d)
    change = n * rng.randint(4, 5) // 10
    wide_power = rng.choice((5, 9, 12, 16, 20, 25))
    fine_power = rng.randint(1, 4)
    wide = _excess(wide_power)
    fine = _excess(fine_power)
    if rng.randrange(2):
        limit = rng.randint(34, 42)
        fine = ("if", "y", "<", 0, 1, limit, limit * limit - fine_power, fine)
    modes = ("if", "x", "<", 0, 1, -change, wide, fine)
    return n, -step, b, d, ("if", "y", "<", 0, 1, 0, modes, 0)


def direct(n, a, b, d, expr):
    """Accumulate each reading using the generated instrument settings."""
    _, _, _, _, _, bias, wide, fine = expr[6]
    change = -bias
    lower = None
    if fine[2] == "<":
        lower = -fine[5]
        fine = fine[7]
    wide_power = -wide[5]
    fine_power = -fine[5]

    score = 0
    for x in range(n):
        offset = (a * x + b) // d
        if offset >= 0:
            continue
        if x < change:
            power = wide_power
        else:
            power = fine_power
            if lower is not None and offset < lower:
                offset = lower
        excess = offset * offset - power
        if excess > 0:
            score += excess
    return score
