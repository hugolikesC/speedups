"""Score a simulated fatigue test on a flexible strip.

A test stand repeats the same number of bending cycles at each setting.
Settings are signed deflections in micrometres, stepped up from a small
initial offset. Each cycle contributes the sixth power of the deflection,
so opposite bends score equally and a neutral setting adds nothing.
The score, in cycles times micrometres to the sixth power, is a proxy
for comparing synthetic tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randint(-15, 5)
    step = rng.randint(1, 6)
    cycles = rng.randint(2, 30)
    stop = start + n * step
    return start, stop, step, cycles


def total(start, stop, step, cycles):
    score = 0
    for deflection in range(start, stop, step):
        squared = deflection ** 2
        score += cycles * squared * squared * squared
    return score


def check(start, stop, step, cycles):
    # Walk back from the final setting, then scale the single-cycle score.
    deflection = stop - step
    single_cycle = 0
    while deflection >= start:
        single_cycle += abs(deflection) ** 6
        deflection -= step
    return single_cycle * cycles
