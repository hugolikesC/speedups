"""Estimate standby fees for a light rail depot's single inspection bay.

One vehicle enters and leaves per cycle. The offsets are seconds from a
reference vehicle's entry and exit to the start of billing. Equal entry and
exit counts mean the bay is empty. At each minute mark the contractor charges
for an empty bay, adding a premium for each second since it cleared.
Fees are in thousandths of a dollar.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle = rng.randint(300, 480)
    service = rng.randint((2 * cycle + 4) // 5, 3 * cycle // 5)
    exit_offset = rng.randrange(cycle)
    entry_offset = exit_offset + service
    base = rng.randint(300, 750)
    premium = rng.randint(1, 3)
    return n, cycle, exit_offset, entry_offset, base, premium


def total(minutes, cycle, exit_offset, entry_offset, base, premium):
    fee = 0
    for minute in range(minutes):
        exits = (60 * minute + exit_offset) // cycle
        entries = (60 * minute + entry_offset) // cycle
        if exits == entries:
            fee += base + premium * (60 * minute + exit_offset - cycle * exits)
    return fee


def check(minutes, cycle, exit_offset, entry_offset, base, premium):
    # Sum minute marks in each empty interval. Include a mark at the
    # instant a vehicle leaves and exclude one at the next entry.
    fee = 0
    empty_seconds = cycle - (entry_offset - exit_offset)
    for cleared in range(-exit_offset, 60 * minutes, cycle):
        first = max(0, (cleared + 59) // 60)
        stop = min(minutes, (cleared + empty_seconds + 59) // 60)
        if first < stop:
            marks = stop - first
            first_wait = 60 * first - cleared
            wait_sum = marks * first_wait + 30 * marks * (marks - 1)
            fee += base * marks + premium * wait_sum
    return fee
