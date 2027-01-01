"""Count railway deliveries that coincide with inspection rounds.

A common slot repeats after the least common multiple of the two gaps.
Two matches closer together would differ by a smaller positive multiple
of both gaps. Thus it suffices to check one period, at most ten deliveries
for these rosters. This assumes forward deliveries and backward rounds.
"""

from math import lcm


def total(first, stop, delivery_gap, latest, cutoff, round_step):
    # Advance along the delivery schedule past the excluded inspection
    # cutoff. The last possible slot must also satisfy both upper bounds.
    if first <= cutoff:
        first += ((cutoff - first) // delivery_gap + 1) * delivery_gap
    last = min(stop - 1, latest)
    if first > last:
        return 0

    # With an inspection every quarter-hour all remaining deliveries match.
    if round_step == -1:
        return 1 + (last - first) // delivery_gap

    gap = -round_step
    period = lcm(delivery_gap, gap)
    end = min(first + period, last + 1)
    while first < end:
        if (latest - first) % gap == 0:
            return 1 + (last - first) // period
        first += delivery_gap
    return 0
