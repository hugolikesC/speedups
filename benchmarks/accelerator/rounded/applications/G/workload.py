"""Sum the source frame positions requested by a 24 fps film transfer.

Each output frame is an independent render starting at reel position zero.
The sum measures forward seek distance in frames, counting repeat requests.
Playback holds each film frame until the next exposure starts, so rounding
down selects the most recent available frame and avoids seeking ahead.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    # Output frames per second as a ratio, including fractional video rates.
    rate, seconds = rng.choice(((25, 1), (50, 1), (30000, 1001), (60000, 1001)))
    first = 24 * rng.randint(2, 12)  # Whole seconds of leader on the reel.
    phase = rng.randint(5, 9)  # Hundredths of a source frame after the in-point.

    # Output frame x occurs x * seconds / rate seconds after the first sample.
    a = 24 * seconds * 100
    b = phase * rate
    d = 100 * rate
    c = (first, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    first = c[0]
    total = 0
    for x in range(n):
        offset = (a * x + b) // d
        total += first + offset
    return total
