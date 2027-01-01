"""Estimate stamp production for a collection sold in matching pairs.

Two presses print different designs. A set takes one strip of each
design, with the same number of stamps per strip. For each possible stop
time x in hundredths of a second, count the individual stamps in complete
sets. The sum is the numerator of the mean for n equally likely stop times
starting at zero. A partly printed strip does not count.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Each calibration ran in cycles of five strips every 13 ticks
    # and ended eight ticks into another cycle with three more strips.
    # The right press ran for one extra cycle. Use the measured average
    # rates to project future output from different starting phases.
    cycles = rng.randint(8_000_000, 12_000_000)
    left = 5 * cycles + 3
    right = left + 5
    leftticks = 13 * cycles + 8
    rightticks = leftticks + 13
    params = {
        "n": n,
        "stamps": rng.randint(4, 10),
        "left": left,
        "right": right,
        "leftticks": leftticks,
        "rightticks": rightticks,
        "leftphase": rng.randint(60, 69) * leftticks // 100,
        "rightphase": rng.randint(10, 19) * rightticks // 100,
    }
    # At tick zero, the fractions printed are leftphase / leftticks
    # and rightphase / rightticks. The left lead is 0.40 to 0.60 strips.
    # The right press gains 1 / (leftticks * rightticks) strip per tick,
    # less than 0.10 strips over 10**15 ticks. After rounding down,
    # counts either tie or the left has exactly one unpaired strip.
    # The near 5/13 rates sample 13 different phases each cycle,
    # so the comparison keeps switching even as the lead shrinks.
    source = (
        "sum(2 * stamps * (((left * x + leftphase) // leftticks) - 1) "
        "if (left * x + leftphase) // leftticks > (right * x + rightphase) // rightticks "
        "else 2 * stamps * ((left * x + leftphase) // leftticks) for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    pairsize = 2 * params["stamps"]
    left = params["left"]
    right = params["right"]
    leftticks = params["leftticks"]
    rightticks = params["rightticks"]
    leftphase = params["leftphase"]
    rightphase = params["rightphase"]
    total = 0
    for x in range(n):
        a = (left * x + leftphase) // leftticks
        b = (right * x + rightphase) // rightticks
        if a > b:
            total += pairsize * (a - 1)
        else:
            total += pairsize * a
    return total
