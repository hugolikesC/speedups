"""Distinguish counts of shared slots from sums of slot numbers and charges.

Zero can be the only shared slot. Opposite slot numbers can also cancel.
Both situations distinguish a sum of indices from a sum of membership flags.
"""


def count_flags(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum(i in other for i in first)


def count_ones(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    if len(first) > len(other):
        first, other = other, first
    return sum(1 for i in first if i in other)


def slot_numbers(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum(i for i in first if i in other)


def double_charge(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum(2 for i in first if i in other)


def float_units(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum(1.0 for i in first if i in other)


def count_loop(a, b, step, c, d, stride):
    first = range(a, b, step)
    other = range(c, d, stride)
    charge = 0
    for i in first:
        if i in other:
            charge += 1
    return charge


def discounted(a, b, step, c, d, stride, free):
    first = range(a, b, step)
    other = range(c, d, stride)
    charge = 0
    for i in first:
        if i in other:
            charge += 0 if i == free else 1
    return charge


def per_slot(a, b, step, c, d, stride, fee):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum(fee for i in first if i in other)


def opening_balance(a, b, step, c, d, stride, balance):
    first = range(a, b, step)
    other = range(c, d, stride)
    return sum((i in other for i in first), balance)


def cases():
    forward = (2, 1701, 3, 1698, -7, -4)
    symmetric = (1024, -1026, -2, -1024, 1025, 4)
    apart = (-600, 600, 2, 599, -601, -2)
    zero_only = (-499, 500, 1, 0, -500000, -1000)
    controls = (count_flags, count_ones, count_loop)
    variants = (slot_numbers, double_charge, float_units)
    rows = [(fn, args, {}) for fn in controls + variants
            for args in (forward, symmetric, apart, zero_only)]
    return rows + [
        (count_flags, (8, 8, 1, 3, 9, 0), {}),
        (count_ones, (0, 901, False, 5, 9, 1), {}),
        (count_flags, (0, 901, True, 900, 0, -2), {}),
        (count_ones, (0, 901, 1, 2, 800, 1.0), {}),
        (count_flags, (5, -800, -2, -800, 5, -2), {}),
        (slot_numbers, (9, -900, -1, -899, -4, 2), {}),
        (discounted, forward, {"free": 2}),
        (discounted, symmetric, {"free": -1024}),
        (discounted, zero_only, {"free": 0}),
        (discounted, zero_only, {"free": -1}),
        (per_slot, forward, {"fee": -3}),
        (per_slot, symmetric, {"fee": 0.25}),
        (per_slot, apart, {"fee": None}),
        (per_slot, zero_only, {"fee": None}),
        (opening_balance, forward, {"balance": -12}),
        (opening_balance, apart, {"balance": 0.5}),
        (opening_balance, (3, 3, 1, 2, 9, 3), {"balance": ""}),
    ]
