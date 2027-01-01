"""Count matching frames in a recording of two LED chasers.

Both strips have the same number of lamps. Phase zero lights the first
lamp on each strip at frame zero. Each controller holds its current lamp
for a fixed number of frames, then advances, wrapping after the last lamp.
Count every frame with the same lamp number lit on both strips, including
consecutive matches. An empty recording has no matches.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    phases = rng.choice((4, 6, 8, 12, 16, 24))
    left_hold = rng.randint(1, 24)
    right_hold = rng.randint(1, 24)
    return n, phases, left_hold, right_hold


def total(n, phases, left_hold, right_hold):
    return sum(
        (frame // left_hold) % phases == (frame // right_hold) % phases
        for frame in range(n)
    )


def check(n, phases, left_hold, right_hold):
    # Simulate the two controllers with separate countdowns.
    left = right = 0
    left_remaining = left_hold
    right_remaining = right_hold
    matches = 0
    for _ in range(n):
        if left == right:
            matches += 1
        left_remaining -= 1
        right_remaining -= 1
        if left_remaining == 0:
            left = 0 if left + 1 == phases else left + 1
            left_remaining = left_hold
        if right_remaining == 0:
            right = 0 if right + 1 == phases else right + 1
            right_remaining = right_hold
    return matches
