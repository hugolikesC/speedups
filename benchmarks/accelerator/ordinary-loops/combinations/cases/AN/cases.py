"""Pack charges with changes to rounding, update order and the final fee.
The same quantities make small edits directly comparable. A shrinking
pack size can reach zero on the last visit, while an empty order skips it.
"""


def charge(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        packs += (units + padding) // size
        units += gain
    return packs * price + 3


def remaining(n, start, loss, price=5):
    units = start
    packs = 2
    for day in range(n):
        packs += units // 8
        units -= loss
    return packs * price - 3


def advance_first(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        units += gain
        packs += (units + padding) // size
    return packs * price + 3


def divide_padding_only(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        packs += units + padding // size
        units += gain
    return packs * price + 3


def leftovers(n, start, gain, size, padding, price):
    units = start
    singles = 0
    for day in range(n):
        singles += (units + padding) % size
        units += gain
    return singles * price + 3


def refund(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        packs -= (units + padding) // size
        units += gain
    return packs * price + 3


def three_extra_packs(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        packs += (units + padding) // size
        units += gain
    return (packs + 3) * price


def varying_padding(n, start, gain, size, padding, price):
    units = start
    packs = 0
    for padding in range(n):
        packs += (units + padding) // size
        units += gain
    return packs * price + 3


def shrinking_size(n, start, loss, size, padding, price):
    units = start
    packs = 0
    for day in range(n):
        packs += (units + padding) // size
        size -= loss
    return packs * price + 3


def cases():
    order = (401, 6, 3, 8, 1, 5)
    return (
        (charge, order, {}),
        (charge, (1, 7, 2, 8, 1, 5), {}),
        (charge, (0, 3, 1, 0, 0, 5), {}),
        (charge, (385, 3, 1, 0, 0, 5), {}),
        (charge, (501, 260, -2, 11), {"padding": 10, "price": 7}),
        (charge, (515, -50, 2, -7, 1, 3), {}),
        (charge, (401, 6, 3, 8.0, 1, 5), {}),
        (charge, (401, 6, 3, 8, None, 5), {}),
        (remaining, (782, 1400, 2), {}),
        (remaining, (385, 0, -3), {"price": 0.5}),
        (advance_first, order, {}),
        (divide_padding_only, order, {}),
        (leftovers, order, {}),
        (refund, order, {}),
        (three_extra_packs, order, {}),
        (varying_padding, order, {}),
        (shrinking_size, (385, 781, 1, 385, 2, 3), {}),
        (shrinking_size, (385, 781, 1, 384, 2, 3), {}),
    )
