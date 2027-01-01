"""Estimate storage and delay fees for a print shop's paper roll.

The shop needs the same positive number of metres each shift, with no
deliveries during the run. After each shift's demand, the shop pays for
each metre still on the roll. A negative balance records unfilled demand
and incurs a delay fee per metre instead. The answer is the total in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    roll_metres = rng.randrange(50, 401, 25)
    metres_per_shift = rng.randint(8, 36)
    storage_cents = rng.randint(1, 3)
    delay_cents = rng.randint(6, 24)
    return n, roll_metres, metres_per_shift, storage_cents, delay_cents


def total(shifts, roll_metres, metres_per_shift, storage_cents, delay_cents):
    fees = 0
    remaining = roll_metres
    for _ in range(shifts):
        remaining -= metres_per_shift
        if remaining < 0:
            fees += (-remaining) * delay_cents
        else:
            fees += remaining * storage_cents
    return fees


def check(shifts, roll_metres, metres_per_shift, storage_cents, delay_cents):
    # Sum the nonnegative end balances as an arithmetic progression.
    covered = min(shifts, max(0, roll_metres // metres_per_shift))
    stored = covered * roll_metres - metres_per_shift * covered * (covered + 1) // 2

    # Subtract the signed total to recover the accumulated shortages.
    net = shifts * roll_metres - metres_per_shift * shifts * (shifts + 1) // 2
    overdue = stored - net
    return stored * storage_cents + overdue * delay_cents
