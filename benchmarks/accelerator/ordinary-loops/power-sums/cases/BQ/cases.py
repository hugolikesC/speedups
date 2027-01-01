"""Charge a signed tracking error as a counter moves past numbered marks.

The ninth power preserves the error sign, so symmetric errors cancel.
Reading the counter before or after the update shifts the entire sequence
by one counter step, independent of the direction of travel. A second
tariff uses the twelfth power to test nonnegative charges at the degree
limit. Reversing the counter step each time requires a fallback.
"""


def charge_then_move(first, stop, stride, counter, step):
    bill = 0
    for mark in range(first, stop, stride):
        bill += ((counter - mark) ** 3) ** 3
        counter += step
    return bill


def move_then_charge(first, stop, stride, counter, step):
    bill = 0
    for mark in range(first, stop, stride):
        counter += step
        bill += ((counter - mark) ** 3) ** 3
    return bill


def charge_from_mark(first, stop, stride, initial, slope):
    bill = 0
    for mark in range(first, stop, stride):
        counter = initial + slope * (mark - first)
        bill += ((counter - mark) ** 3) ** 3
    return bill


def steep_charge(first, stop, stride, counter, step):
    bill = 0
    for mark in range(first, stop, stride):
        error = counter - mark
        bill += ((error**2) ** 3) ** 2
        counter += step
    return bill


def alternating_charge(first, stop, stride, counter, step):
    bill = 0
    for mark in range(first, stop, stride):
        bill += ((counter - mark) ** 3) ** 3
        counter += step
        step = -step
    return bill


def cases():
    hi = 999_999_999_990_000
    lo = -hi
    descent = (hi, hi - 1153, -3)
    return [
        # 385 marks. Errors run from 576 to -576 unless the move comes first.
        (charge_then_move, descent + (hi + 576, -6), {}),
        (move_then_charge, descent + (hi + 576, -6), {}),
        (move_then_charge, descent + (hi + 582, -6), {}),
        (charge_from_mark, descent + (hi + 576, 2), {}),
        (charge_from_mark, descent + (hi + 570, 2), {}),
        # Opposing motion on 384 marks, a stationary counter on 383, then
        # the sign reversal of the second case with ascending marks.
        (charge_then_move, (lo, lo - 1152, -3, lo + 20, 6), {}),
        (move_then_charge, (lo, lo - 1152, -3, lo + 20), {"step": 6}),
        (charge_from_mark, (lo, lo - 1152, -3, lo + 20), {"slope": -2}),
        (charge_then_move, (hi, hi - 1149, -3, hi, 0), {}),
        (move_then_charge, (lo, lo + 1153, 3, lo - 576, 6), {}),
        (charge_then_move, (3, 3, -2, 5, 6), {}),
        (move_then_charge, (5, 4, -7, 3, -2), {}),
        (charge_then_move, (5, 0, 0, 2, 4), {}),
        # Large gaps, exact tracking and a stationary counter.
        (steep_charge, descent + (lo, 7), {}),
        (steep_charge, (lo, lo + 3000, 2, lo, 2), {}),
        (steep_charge, (749, -750, -1, 0, 0), {}),
        # Changing the counter step leaves the range length fixed.
        (alternating_charge, descent + (hi, -6), {}),
        (alternating_charge, (lo, lo + 1153, 3, lo, 6), {}),
        (alternating_charge, (385, -1, -1, 194, -3), {}),
        (alternating_charge, (5, -1, -2, 5, 4), {}),
    ]
