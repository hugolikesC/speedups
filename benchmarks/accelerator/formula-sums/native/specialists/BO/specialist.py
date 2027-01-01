"""Compute incoming crew minutes by counting shift changes.

The first job starts in the first shift. Jobs last less than their fixed
spacing, which is at most one shift, so each change can split at most one
job. At a change t through the final occupied minute, the first job ending
at or after t has last occupied minute t + r, where r = (last - t) % gap.
It started strictly before t exactly when r < last - first. The incoming
crew then works r + 1 minutes and records notes.

Successive changes visit every residue congruent to last modulo the gcd
once per cycle. The qualifying offsets form an arithmetic progression.
The generator's five-minute grid and gap at most 360 bound the cycle at
72 changes. Only the shorter part of one cycle needs individual checks.
"""

from math import gcd


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    gap = params["gap"]
    shift = params["shift"]
    last = params["last"]
    changes = (last + (n - 1) * gap) // shift
    if not changes:
        return 0

    span = last - params["first"]
    base = params["notes"] + 1
    if changes == 1:
        offset = (last - shift) % gap
        return base + offset if offset < span else 0

    unit = gcd(gap, shift)
    period = gap // unit
    cycles, tail = divmod(changes, period)

    # Round up to a whole cycle if subtracting its suffix is cheaper.
    subtract = 2 * tail > period
    if subtract:
        cycles += 1
        times = range((tail + 1) * shift, period * shift + 1, shift)
    else:
        times = range(shift, tail * shift + 1, shift)

    partial = 0
    for t in times:
        offset = (last - t) % gap
        if offset < span:
            partial += base + offset
    if not cycles:
        return partial

    # Count offsets low, low + unit, ... strictly below span.
    low = last % unit
    hits = (span + unit - 1 - low) // unit
    full = hits * (2 * (base + low) + (hits - 1) * unit) // 2
    return cycles * full + (-partial if subtract else partial)
