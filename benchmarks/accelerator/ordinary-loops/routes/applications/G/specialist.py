"""Count train and shuttle coincidences by solving for the train index."""

from math import gcd


def total(first_train, train_stop, train_gap, last_pickup, pickup_stop, pickup_step):
    # Train index k starts at zero. A pickup minute must be strictly
    # above pickup_stop and at most last_pickup, so lo < k <= hi.
    lo = max(-1, (pickup_stop - first_train) // train_gap)
    hi = (min(train_stop - 1, last_pickup) - first_train) // train_gap
    if hi <= lo:
        return 0

    # For minute service every arrival in the overlap has a shuttle.
    gap = -pickup_step
    if gap == 1:
        return hi - lo

    # k * train_gap must equal last_pickup - first_train modulo gap.
    # Divide by the common factor to get one residue class of indices.
    common = gcd(train_gap, gap)
    delta = last_pickup - first_train
    if delta % common:
        return 0
    period = gap // common
    if period == 1:
        return hi - lo
    inverse = pow(train_gap // common, -1, period)
    phase = (delta // common * inverse) % period
    return (hi - phase) // period - (lo - phase) // period
