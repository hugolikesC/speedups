"""Replay a target game's scoring sequence with optional missed beats."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Build one repeating phrase and a score snapshot taken during a streak."""
    bits = Random(seed).getrandbits
    banked_streak = 1 + bits(3)
    streak = banked_streak + 1 + bits(2)
    score = 2000 + 25 * bits(8) + sum(range(1, banked_streak + 1))
    pending = sum(range(banked_streak + 1, streak + 1))

    length = 6 + bits(2)
    checkpoint = 1 + bits(1)
    missed = length - 2 if bits(1) else None
    phrase = []
    for beat in range(length):
        if beat == missed:
            # A miss forfeits the pending bonus but keeps the posted score.
            step = ((1, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))
        else:
            points = 25 * (1 + bits(2))
            if beat == checkpoint:
                # Include this hit's new streak length in the immediate payout.
                step = ((1, 1, 1, points + 1), (0, 1, 0, 1), (0, 0, 0, 0))
            else:
                step = ((1, 0, 0, points), (0, 1, 0, 1), (0, 1, 1, 1))
        phrase.append(step)
    return (score, streak, pending), tuple(phrase), ticks


def direct(state, schedule, ticks):
    """Replay hits and misses using the scoring rules, one beat at a time."""
    if ticks == 0:
        return state
    score, streak, pending = state
    # The checkpoint offset contains one extra point for the current hit.
    beats = tuple((award[3] - award[2], award[2]) for award, _, _ in schedule)
    for points, checkpoint in islice(cycle(beats), ticks):
        if not points:
            streak = pending = 0
            continue
        score += points
        streak += 1
        pending += streak
        if checkpoint:
            score += pending
            pending = 0
    return score, streak, pending
