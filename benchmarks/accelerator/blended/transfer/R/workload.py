"""Second moment of camera marker heights on a synthetic downhill trail.

A survey places a pole at the start of each two-metre segment. Every
target is mounted the same distance above the local ground. The camera
log records its height in whole decimetres relative to the ground at the
trailhead, rounding down even below zero.

Two survey teams cover overlapping stretches. Each photographs the poles
in the overlap. They take extra frames near the reference level, and some
surveys also repeat shots on the shaded lower trail. Return the sum of
squared recorded heights across all frames, in square decimetres, before
normalization. Long runs extrapolate the same synthetic grade.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    mount_cm = rng.randint(145, 225)
    drop_cm = rng.randint(4, 9)

    # (x - first)(x - last) is nonpositive throughout the shared stretch.
    first = rng.randint(5, 12)
    last = first + rng.randint(4, 12)
    teams = ("if", "x", "<=", 1, -first-last, first*last, 2, 1)

    band_dm = rng.randint(2, 6)
    repeats = rng.randint(3, 5)
    frames = ("if", "y", "<=", 1, 0, -band_dm**2, repeats, 1)
    if rng.randrange(2):
        shade_dm = rng.randint(9, 22)
        frames = ("if", "y", "<", 0, 1, shade_dm, 2, frames)

    observed = ("*", ("*", teams, frames), ("*", "y", "y"))
    return n, -drop_cm, mount_cm, 10, observed


def direct(n, a, b, d, expr):
    _, (_, teams, frames), _ = expr
    span = isqrt(teams[4]**2 - 4*teams[5])
    first = (-teams[4] - span) // 2
    last = first + span

    shade = None
    if frames[3] == 0:
        shade = -frames[5]
        frames = frames[7]
    band = isqrt(-frames[5])
    repeats = frames[6]

    moment = 0
    for segment in range(n):
        height = (b + segment*a) // d
        views = 2 if first <= segment <= last else 1
        if abs(height) <= band:
            shots = repeats
        elif shade is not None and height < shade:
            shots = 2
        else:
            shots = 1
        moment += views * shots * height * height
    return moment
