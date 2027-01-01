"""Bill lane A for its share of a parcel hub's rented staging bay.

Each lane fills its quota of cages evenly over each planning interval
in minutes. Lane B starts with some full cages. At the end of each minute,
the lane with more full cages gets the bay. Ties go to A. Until pickup,
each minute of bay use costs a flat fee plus a fee per full cage, in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    ready_b = rng.randint(2, 4)
    # One extra cage per interval lets A catch up around mid-wave.
    interval = max(1, n // (2 * ready_b))
    quota_b = rng.randint((interval + 1) // 2, 3 * interval // 2)
    quota_a = quota_b + 1
    bay_rate = rng.randint(15, 60)
    cage_rate = rng.randint(1, 4)
    return n, interval, quota_a, quota_b, ready_b, bay_rate, cage_rate


def total(minutes, interval, quota_a, quota_b, ready_b, bay_rate, cage_rate):
    bill = 0
    for minute in range(minutes):
        cages_a = (quota_a * (minute + 1)) // interval
        if cages_a >= (quota_b * (minute + 1) + ready_b * interval) // interval:
            bill += bay_rate + cage_rate * cages_a
    return bill


def check(minutes, interval, quota_a, quota_b, ready_b, bay_rate, cage_rate):
    # Carry unfinished cages forward. Count minutes of bay use and
    # cage-minutes separately, then apply both rates at pickup.
    current_a, current_b = 0, ready_b
    partial_a = partial_b = 0
    bay_minutes = cage_minutes = 0
    for _ in range(minutes):
        new_a, partial_a = divmod(partial_a + quota_a, interval)
        new_b, partial_b = divmod(partial_b + quota_b, interval)
        current_a += new_a
        current_b += new_b
        if current_b > current_a:
            continue
        bay_minutes += 1
        cage_minutes += current_a
    return bay_minutes * bay_rate + cage_minutes * cage_rate
