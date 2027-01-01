"""Total squared registration error inside a tilted photo on a printed poster.

Pixel centres start at (0, 0) and run right and down. The photo is centred
on the sheet. Its four edges count, and the sheet clips any overhang.
A simulated colour layer stretches uniformly about the first pixel and
has a small offset normal to the top edge of the photo. Score only that
normal component of the displacement, in squared millionths of a pixel.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Both frame axes have length 65, so projected distances stay integral
    # in units of 1/65 pixel. The photograph can tilt either way.
    run, rise = rng.choice(((63, 16), (60, 25), (56, 33), (52, 39)))
    if rng.randrange(2):
        rise = -rise
    span_u = rng.randint(47, 52) * width
    span_v = rng.randint(30, 39) * height

    # Double the centre projections to keep half-pixel centres exact.
    u2 = run * (width - 1) + rise * (height - 1)
    v2 = -rise * (width - 1) + run * (height - 1)
    rules = (
        (run, rise, (u2 + span_u) // 2),
        (-run, -rise, (span_u - u2) // 2),
        (-rise, run, (v2 + span_v) // 2),
        (rise, -run, (span_v - v2) // 2),
    )

    # A stretch of 65 * gain parts per million gives normal displacement
    # bias + gain * (-rise*x + run*y) in millionths of a pixel.
    gain = rng.randint(1, 10)
    bias = rng.randint(-600, 600)
    sx, sy = -gain * rise, gain * run
    c = (bias * bias, 2 * bias * sx, 2 * bias * sy,
         sx * sx, 2 * sx * sy, sy * sy, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    (ux, uy, umax), (_, _, neg_umin), (vx, vy, vmax), (_, _, neg_vmin) = rules
    umin, vmin = -neg_umin, -neg_vmin
    # The y slope is positive. Recover the displacement from its square.
    sy = isqrt(c[5])
    gain = sy // vy
    bias = c[2] // (2 * sy)
    total = 0
    for x in range(width):
        u = ux * x
        v = vx * x
        for y in range(height):
            if vmin <= v <= vmax and umin <= u <= umax:
                error = bias + gain * v
                total += error * error
            u += uy
            v += vy
    return total
