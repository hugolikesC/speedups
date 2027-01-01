"""Measure timing error across possible cuts between two animation layers.

A preview tool pairs foreground frame x with background frame y. Its clock
ticks 600 times per second, so 24, 25 and 30 fps have exact integer steps.
The foreground may start up to one frame after the background. The tool
allows different amounts of lead and lag around a synchronized cut.

One decoder advances both streams from their starts. Its lookahead budget
counts the combined media duration of the frames skipped to reach the pair.
The quality report sums squared timestamp differences in ticks squared over
all eligible pairs, the numerator of their mean squared synchronization error.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    fg = 600 // rng.choice((24, 25, 30))
    bg = 600 // rng.choice((24, 25, 30))
    phase = rng.randrange(fg)

    # The editor sets tolerances relative to the shorter preview, allowing
    # at least one frame in either direction even on a very short clip.
    span = min(width * fg, height * bg)
    late = max(fg, span * rng.randint(15, 26) // 100)
    early = max(bg, span * rng.randint(12, 23) // 100)
    # Reaching the same time in both layers consumes twice that duration.
    lookahead = span * rng.randint(110, 160) // 100

    rules = (
        (fg, -bg, late - phase),
        (-fg, bg, early + phase),
        (fg, bg, lookahead),
    )
    # Expand (phase + fg*x - bg*y) squared.
    c = (phase * phase, 2 * phase * fg, -2 * phase * bg,
         fg * fg, -2 * fg * bg, bg * bg, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    fg, bg, budget = rules[2]
    phase = c[1] // (2 * fg)
    late_bound, early_bound = rules[0][2], rules[1][2]
    total = 0
    for x in range(width):
        front = fg * x
        earliest = front - late_bound
        remaining = budget - front
        if remaining < 0 or remaining < earliest:
            break  # Subsequent foreground frames also exceed the budget.
        latest = min(front + early_bound, remaining)
        stamp = front + phase
        for y in range(height):
            back = bg * y
            if back > latest:
                break
            if back >= earliest:
                error = stamp - back
                total += error * error
    return total
