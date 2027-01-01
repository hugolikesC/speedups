"""Count coincident ventilation checks using the indices of the exhaust log."""

from math import gcd


def total(supply_start, supply_stop, supply_step, exhaust_start, exhaust_stop, exhaust_step):
    # Exhaust check k occurs at exhaust_start + k * exhaust_step. The supply
    # stop is excluded, while the supply start is included. Keep before < k <= last.
    before = max(-1, (supply_stop - exhaust_start) // exhaust_step)
    latest = min(supply_start, exhaust_stop - 1)
    last = (latest - exhaust_start) // exhaust_step
    if last <= before:
        return 0
    if supply_step == -1:
        return last - before

    # The elapsed time back from the newest supply check must be a multiple
    # of its period, so k * exhaust_step equals delta modulo supply_period.
    supply_period = -supply_step
    delta = supply_start - exhaust_start
    common = gcd(supply_period, exhaust_step)
    if delta % common:
        return 0
    stride = supply_period // common
    if stride == 1:
        return last - before

    # After division the periods are coprime. The matching indices form
    # one residue class, so subtract counts at the two inclusive cutoffs.
    inverse = pow(exhaust_step // common, -1, stride)
    phase = (delta // common * inverse) % stride
    return (last - phase) // stride - (before - phase) // stride
