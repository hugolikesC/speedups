"""Shared supply loss in a thermal printer drawing a black calibration wedge.

Each row fires all black dots together for one pulse. The driver holds
current per dot fixed, so loss in the common supply trace grows with the
square of the black dot count. The result is energy in nanojoules.
"""


from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial = rng.randint(24, 96)
    gain = rng.randint(103, 400)
    # Short jobs print the start of a longer test pattern. Even the full
    # wedge fits the head's 512 dots. The edge starts partway into a dot.
    span = max(n, rng.randint(1200, 3600))
    phase = rng.randrange(span)
    loss = rng.randint(4, 36)  # nanojoules lost for a single active dot

    # A binary head leaves a partly covered dot white. The whole extra
    # dots y widen the initial stripe, giving loss * (initial + y)^2.
    c = (loss * initial * initial, 0, 2 * loss * initial, 0, 0,
         loss, 0, 0, 0, 0)
    return n, gain, phase, span, c


def direct(n, a, b, d, c):
    loss = c[5]
    initial = c[2] // (2 * loss)
    energy = 0
    for x in range(n):
        black = initial + (a * x + b) // d
        energy += loss * black * black
    return energy
