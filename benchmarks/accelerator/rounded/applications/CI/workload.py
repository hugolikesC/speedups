"""Change in fine actuator heating as a pallet lift descends.

A coarse drive selects the nearest height increment. A spring-loaded trim
stage takes up the signed error. Assume coil current is proportional to spring
compression. At equal tick durations, the sum of squared compressions in
square micrometres measures heating up to a constant factor. Subtract the
heating at the neutral preload so easing the spring earns a credit.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = rng.choice((100, 160, 200, 250, 320, 400))
    a = -rng.randint(5, 20)  # Micrometres per tick, positive axis upward.
    start = rng.randint(-d, d)
    preload = rng.randint(250, 400)

    # A half increment before flooring rounds ties upward even below zero.
    b = start + d // 2
    # Compression is preload + start + a*x - d*y. The signed correction
    # is at most 200 micrometres in magnitude, so the spring stays loaded.
    bias = preload + start
    c = (bias * bias - preload * preload, 2 * bias * a, -2 * bias * d,
         a * a, -2 * a * d, d * d, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    half = d // 2
    start = b - half
    preload = -c[2] // (2 * d) - start
    neutral = preload * preload
    total = 0
    for x in range(n):
        target = start + a * x
        coarse = (target + half) // d
        trim = target - coarse * d
        compression = preload + trim
        total += compression * compression - neutral
    return total
