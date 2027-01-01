"""Sum signed calibration offsets in microvolts along an encoder scan.

The probe starts near zero and advances two ticks per reading. Its rate
is measured in microvolts per tick. Readings below the fixed reference
of 24 microvolts reduce the total. An empty scan contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(-9, 9)
    rate = rng.randint(1, 6)
    step = 2
    reference = 24
    return n * step, base, step, rate, reference


def total(span, base, step, rate, reference, /):
    return sum(rate * position - reference for position in range(base, span + base, step))


def check(span, base, step, rate, reference, /):
    # Opposite readings in the arithmetic progression have the same sum.
    count = span // step
    first = rate * base - reference
    last = rate * (base + span - step) - reference
    return count * (first + last) // 2
