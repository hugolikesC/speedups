"""Sum installation times in milliseconds for a sign maker's layout estimates.

Large letters form two-letter codes before a caption in small letters.
A placement head travels from the left edge to each slot centre and back
at one millimetre per millisecond. Pitches include spacing. The large vinyl
letters take more space, while the small cast letters cost more in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    large_pitch = rng.randrange(160, 241, 10)
    small_pitch = rng.randrange(65, 101, 5)
    large_cost = rng.randrange(250, 381, 5)
    small_cost = rng.randrange(405, 531, 5)

    # Start from a proposed mix and leave less than one letter in reserve.
    codes = (n * rng.randint(42, 58) + 99) // 100
    caption = (max(0, h - 1) * rng.randint(42, 58) + 50) // 100
    width = 2 * codes * large_pitch + caption * small_pitch + rng.randrange(small_pitch)
    budget = 2 * codes * large_cost + caption * small_cost + rng.randrange(large_cost)
    setup_ms = rng.randrange(45000, 90001, 1000)
    large_ms = rng.randrange(1300, 2401, 100)
    small_ms = rng.randrange(2500, 4501, 100)
    return (2 * n, h, large_pitch, small_pitch, width, large_cost, small_cost,
            budget, setup_ms, large_ms, small_ms)


def total(max_large, small_options, large_pitch, small_pitch, width,
          large_cost, small_cost, budget, setup_ms, large_ms, small_ms):
    duration = 0
    for large in range(max_large, 0, -2):
        for small in range(small_options):
            if (large * large_pitch + small * small_pitch <= width
                    and large * large_cost + small * small_cost <= budget):
                # Round trips to consecutive centres cost 1, 3, 5, ... pitches.
                duration += (setup_ms + large * large_ms + small * small_ms
                             + large_pitch * large * (large + 2 * small)
                             + small_pitch * small**2)
    return duration


def check(max_large, small_options, large_pitch, small_pitch, width,
          large_cost, small_cost, budget, setup_ms, large_ms, small_ms):
    duration = 0
    heading_ms = setup_ms
    for letters in range(1, max_large + 1):
        heading_ms += large_ms + (2 * letters - 1) * large_pitch
        if (max_large - letters) % 2:
            continue
        room = (width - letters * large_pitch) // small_pitch
        funds = (budget - letters * large_cost) // small_cost
        last_caption = min(small_options - 1, room, funds)
        if last_caption < 0:
            continue
        duration += heading_ms
        layout_ms = heading_ms
        position = letters * large_pitch
        for _ in range(last_caption):
            layout_ms += small_ms + 2 * position + small_pitch
            duration += layout_ms
            position += small_pitch
    return duration
