"""Count processing effort for simulated batches of usage readings.

A billing simulation adds one meter at the start of each new window.
Batch x captures one reading from every meter active when the batch opens.
It posts those readings a few minutes later. Both timestamps are in whole
minutes from the start of window zero. Floor division by the window length
assigns an exact boundary to the new window.

A batch normally costs a fixed number of work units per reading. If posting
falls in the next window, the simulator also reopens the previous ledger
and rechecks each original reading. The posting delay is shorter than one
window, so the two windows can only be identical or adjacent.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    window = rng.choice((30, 45, 60))
    # The spacing is coprime to the window length. A complete cycle visits
    # each minute offset once. The final 'delay' offsets cross the boundary.
    # Every 1,000 batches contain at least 16 cycles, each with both outcomes.
    spacing = rng.choice((11, 13, 17, 19, 23))
    phase = rng.randrange(window)
    delay = rng.randint(3, 10)
    opening = (spacing, phase, window)
    posting = (spacing, phase + delay, window)

    meters = rng.randint(8, 48)
    record = rng.randint(2, 5)
    recheck = rng.randint(1, 3)
    reopen = rng.randint(6, 20)
    # Window y starts with meters + y readings to collect.
    normal = (meters * record, 0, record, 0, 0, 0, 0, 0, 0, 0)
    rate = record + recheck
    adjacent = (reopen + meters * rate, 0, rate, 0, 0, 0, 0, 0, 0, 0)
    return n, opening, "<", posting, adjacent, normal


def direct(n, left, rel, right, yes, no):
    """Visit the batches in order, charging the rate for their opening roster."""
    assert rel == "<"
    spacing, phase, window = left
    post_spacing, post_phase, post_window = right
    adjacent_base, adjacent_rate = yes[0], yes[2]
    normal_base, normal_rate = no[0], no[2]
    effort = 0
    for x in range(n):
        opened = (spacing*x + phase) // window
        posted = (post_spacing*x + post_phase) // post_window
        if opened < posted:
            effort += adjacent_base + adjacent_rate*opened
        else:
            effort += normal_base + normal_rate*opened
    return effort
