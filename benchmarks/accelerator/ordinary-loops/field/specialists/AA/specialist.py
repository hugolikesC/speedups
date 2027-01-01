"""Count ticket sales in pairs of weeks, one week under each seating plan.

Take whole weeks from the beginning and end of the run. Rounding the
number of pairs to the nearest integer leaves at most seven performances
in the gap or overlap around the balcony change.
"""


def total(days, opening_weekday, requests, old_capacity, new_capacity):
    if days <= 0:
        return 0

    pairs, extra = divmod(days, 14)
    if extra > 7:
        # The two blocks overlap. The first block ends on an exclusive
        # boundary with the opening weekday. Count back from that boundary
        # and subtract the wrong seating plan on each side of the change.
        pairs += 1
        extra = 14 - extra
        start = opening_weekday - extra
        first, second = new_capacity, old_capacity
        sign = -1
    else:
        start = opening_weekday
        first, second = old_capacity, new_capacity
        sign = 1

    paired_sales = 0
    if pairs:
        for weekday in range(7):
            demand = requests[weekday]
            paired_sales += demand if demand < old_capacity else old_capacity
            paired_sales += demand if demand < new_capacity else new_capacity

    # An odd run puts its middle performance under the new plan.
    middle = extra // 2
    correction = 0
    for offset in range(extra):
        demand = requests[(start + offset) % 7]
        capacity = first if offset < middle else second
        correction += demand if demand < capacity else capacity
    return pairs * paired_sales + sign * correction
