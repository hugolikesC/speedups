"""Storage charges for readings indexed relative to a recorder trigger.

At two million readings per second the default start includes one full
day before sample zero. Prices and totals are in nanocents. The stop is
exclusive, so stop=1 includes the trigger and stop=0 omits it.
"""


def capture_cost(stop, price, first=-172_800_000_000):
    charge = 0
    for sample in range(first, stop):
        charge += price
    return charge


def witnesses():
    # Each reading contributes once. Derive the default count from the
    # recording rate, then add or remove the signed offset of the stop.
    second = 2_000_000
    day = 24 * 60 * 60 * second
    through_trigger = (day + 1) * 17
    # A shorter capture starts half a second before the trigger.
    short = (second // 2 + 23) * 9
    return [
        (capture_cost, (1, 17), {}, through_trigger),
        (capture_cost, (1,), {"price": 17}, through_trigger),
        (capture_cost, (), {"price": 17, "stop": 1}, through_trigger),
        (capture_cost, (1, 17, -day), {}, through_trigger),
        (capture_cost, (0,), {"price": 5}, day * 5),
        (capture_cost, (-7, 12), {}, (day - 7) * 12),
        (capture_cost, (23, 9, -1_000_000), {}, short),
        (capture_cost, (23,), {"first": -1_000_000, "price": 9}, short),
    ]
