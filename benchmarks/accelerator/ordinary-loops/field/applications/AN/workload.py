"""Count matching readings on two classroom clocks during an n-second day.

Both hands start at twelve. Each clock advances one mark around its
twelve-hour dial every time its own tick interval in seconds elapses.
Read both at integer seconds 0 through n - 1, after any ticks at that
instant. Each second of agreement counts, even if neither hand moved.
"""

from random import Random


def generate(seed, n):
    left_interval, right_interval = Random(seed).sample(range(1, 13), 2)
    return n, left_interval, right_interval


def total(n, left_interval, right_interval):
    return sum(
        (second // left_interval) % 12 == (second // right_interval) % 12
        for second in range(n)
    )


def check(n, left_interval, right_interval):
    """Move each hand one mark when its countdown reaches zero."""
    left = right = 12
    left_wait = left_interval
    right_wait = right_interval
    matches = 0
    for _ in range(n):
        if left == right:
            matches += 1
        left_wait -= 1
        right_wait -= 1
        if left_wait == 0:
            left = 1 if left == 12 else left + 1
            left_wait = left_interval
        if right_wait == 0:
            right = 1 if right == 12 else right + 1
            right_wait = right_interval
    return matches
