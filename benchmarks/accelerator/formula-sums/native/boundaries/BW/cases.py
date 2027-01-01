"""A storage contract switches between a daily fee and a service credit
according to a capacity margin. The cubic rates deliberately reach opposite
coefficient limits, so moving a switch by one day can reverse a large charge.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    cap = 10**6
    horizon = 10**15
    peak = (cap, -cap, cap, cap)
    trough = (-cap, cap, -cap, -cap)
    debit = (0, 0, 0, cap)
    rebate = (0, 0, 0, -cap)
    fee = (rng.randint(50, 250), rng.randint(1, 20), 3, cap)
    credit = (-rng.randint(20, 100), -5, -2, -cap)

    touch = rng.randint(2, 61)
    pair = rng.randint(3, 123)
    left = rng.randint(12, 80)
    right = rng.randint(150, 239)
    scale = (2 * horizon) // (left * right)
    span = rng.randint(10**12, horizon // 2)
    late = rng.randint(43_000_000, 44_700_000)

    # Around 84 percent of the way through the contract, opposite cubic
    # amounts nearly cancel. Shift that boundary by a single day.
    split = 840_896_415_253_715
    schedules = (
        (0, (0, 0, 0), fee, credit),
        (1, (0, 1, 0), trough, peak),
        (3, (-2 * horizon, 0, 2 * horizon), peak, trough),
        (64, (touch * touch, -2 * touch, 1), credit, fee),
        (128, (-pair * (pair + 1), 2 * pair + 1, -1), debit, rebate),
        (250, (scale * left * right, -scale * (left + right), scale), fee, credit),
        (horizon, (-split, 1, 0), debit, rebate),
        (horizon, (-split - 1, 1, 0), debit, rebate),
        # Exact hits on both endpoints, then two just inside.
        (horizon, (0, -2 * (horizon - 1), 2), trough, peak),
        (horizon, (2 * (horizon - 2), -horizon, 1), peak, trough),
        # Cross between the last two days, or touch only the excluded end.
        (horizon - 1, (2 * horizon - 5, -2, 0), credit, fee),
        (horizon, (2 * horizon, -2, 0), peak, trough),
        (horizon, (-2 * horizon, 3, 0), fee, credit),
        # A tangent and its neighbors move a narrow band through zero.
        (span, (late * late - 1, -2 * late, 1), peak, trough),
        (span, (late * late, -2 * late, 1), peak, trough),
        (span, (late * late + 1, -2 * late, 1), peak, trough),
    )
    for n, guard, yes, no in schedules:
        for op in ("<", "<=", "==", "!=", ">=", ">"):
            yield n, guard, op, yes, no
