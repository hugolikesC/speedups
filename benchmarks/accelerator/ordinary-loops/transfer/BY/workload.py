"""Compute the binding line's net adjustment in cents for a print job.

Each black and white copy needs a color cover. The color press starts early
to build a reserve. At each one-second check, a spare cover earns a credit.
If all covers are committed, the shop pays a standby fee, even on a tie.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    color_ppm = rng.randint(121, 133)
    mono_ppm = color_ppm + rng.randint(13, 16)
    # Preprint enough covers for the faster press to catch up near mid-run.
    target_percent = rng.randint(45, 55)
    covers = (n * target_percent * (mono_ppm - color_ppm) + 3000) // 6000
    credit = rng.randint(1, 3)
    standby = rng.randint(4, 7)
    return n, color_ppm, mono_ppm, covers, credit, standby


def total(n, color_ppm, mono_ppm, covers, credit, standby):
    adjustment = 0
    for second in range(n):
        color = (color_ppm * second + 60 * covers) // 60
        mono = (mono_ppm * second) // 60
        if color > mono:
            adjustment += credit
        else:
            adjustment -= standby
    return adjustment


def check(n, color_ppm, mono_ppm, covers, credit, standby):
    # Track unpaired covers and let each press carry its fractional progress.
    spare = covers
    color_progress = 0
    mono_progress = 0
    covered_seconds = 0
    for _ in range(n):
        if spare > 0:
            covered_seconds += 1
        printed, color_progress = divmod(color_progress + color_ppm, 60)
        needed, mono_progress = divmod(mono_progress + mono_ppm, 60)
        spare += printed - needed
    return covered_seconds * (credit + standby) - n * standby
