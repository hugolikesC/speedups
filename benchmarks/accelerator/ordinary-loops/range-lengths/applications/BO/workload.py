"""Sum signed cube volumes in a geometry calibration sweep.

Each encoder position gives a cube's edge length in picometres. The sweep
starts near one centimetre and advances one picometre per sample. The scale
counts cubes added or removed at each position. The result is the net change
in cubic picometres, with zero change for an empty sweep.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(-10, 10)
    scale = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    step = 1
    span = n * step
    return span, base, step, scale


def total(span, base, step, scale, /):
    return sum(scale * position**3 for position in range(base, span + base, step))


def check(span, base, step, scale, /):
    # Write twice each position as centre + d. Symmetry cancels the odd
    # powers of d. The sum of d squared is n * (n**2 - 1) * step**2 / 3.
    n = span // step
    centre = 2 * base + (n - 1) * step
    return scale * n * centre * (centre**2 + (n**2 - 1) * step**2) // 8
