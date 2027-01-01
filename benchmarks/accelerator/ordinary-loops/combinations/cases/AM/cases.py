"""Pack charges with fixed inputs, reused names and mutable order records.

A loop target replaces its old value on every visit. A rebound divisor can
reach zero partway through an order. Updates to an argument remain visible
even when a later lookup or division fails.
"""


def packed(n, opening, rise, padding, step, price):
    current = opening
    count = 0
    for day in range(n):
        count += (current + padding) // step
        current += rise
    return count * price + 3


def declining(n, opening, drop):
    current = opening
    count = 0
    for day in range(n):
        count += current // 6
        current -= drop
    return count * 7 - 2


def reset_quantity(n, opening, rise, price):
    current = opening
    count = 0
    for current in range(n):
        count += (current + 3) // 4
        current += rise
    return count * price


def last_price(n, opening, rise, price):
    current = opening
    count = 0
    for price in range(n):
        count += (current + 3) // 4
        current += rise
    return count * price


def changing_rise(n, opening, price):
    current = opening
    count = 0
    for n in range(n):
        count += current // 7
        current += n
    return count * price


def shrinking_step(n, opening, step, drop):
    step = opening
    count = 0
    for day in range(n):
        count += (step + 5) // step
        step -= drop
    return count * 4


def order_record(n, record, rise):
    current = record
    count = 0
    for day in range(n):
        count += (current[0] + 3) // 4
        current[0] += rise
    return count * current[1]


def remaining_slots(n, opening, slots):
    current = opening
    count = 0
    for day in range(n):
        count += current // slots["width"]
        current += 1
        slots["width"] -= 1
    return count * 9


def cases():
    return (
        (packed, (513, 4, 3, 3, 4, 9), {}),
        (packed, (501, -9, 2, 1), {"step": 5, "price": -3}),
        (packed, (385, 8, 0, 3, 4, 2.5), {}),
        (packed, (0, 1, 1, 0, 0, 1), {}),
        (packed, (401, 1, 1, 0, 0, 1), {}),
        (declining, (601, 3600, 6), {}),
        (declining, (7, 8, 3), {}),
        (reset_quantity, (513, 4, 3, 9), {}),
        (last_price, (513, 4, 3, 9), {}),
        (last_price, (3, 4, 3), {"price": None}),
        (last_price, (0, 4, 3, None), {}),
        (changing_rise, (401, 17, 4), {}),
        (shrinking_step, (397, 397, 6, 1), {}),
        (shrinking_step, (398, 397, 6, 1), {}),
        (order_record, (513, [4, 9], 3), {}),
        (order_record, (5, [4], 3), {}),
        (order_record, (1, (4, 9), 3), {}),
        (remaining_slots, (390, 42, {"width": 390}), {}),
        (remaining_slots, (391, 42, {"width": 390}), {}),
        (remaining_slots, (1, 8, {}), {}),
    )
