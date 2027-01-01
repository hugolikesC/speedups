"""A price or divisor can be rebound before a pack count is returned.
Nested calls may have their own rates or read a later value from a closure.
Fractional inputs, repetition by a string price and errors test Python types.
"""


def full_packs(n, initial, growth, divisor=12, *, price=7):
    units = initial
    count = 0
    for day in range(n):
        count += units // divisor
        units += growth
    return count * price


def sixes(n, initial, loss, price):
    count = 1
    units = initial
    for day in range(n):
        count += (units + 5) // 6
        units -= loss
    return count * price - 4


def closing_price(n, initial, growth, divisor, price):
    price = initial
    count = 0
    for day in range(n):
        count += price // divisor
        price += growth
    return count * price


def running_divisor(n, initial, growth, divisor, price):
    units = initial
    divisor = 1
    for day in range(n):
        divisor += units // divisor
        units += growth
    return divisor * price


def squared_count(n, initial, growth, divisor, price):
    units = initial
    price = 0
    for day in range(n):
        price += units // divisor
        units += growth
    return price * price


def bundled(n, initial, growth, divisor, price):
    def full_packs(divisor, price):
        units = initial
        count = 0
        for day in range(n):
            count += units // divisor
            units += growth
        return count * price

    return full_packs(2 * divisor, price + 1)


def revised(n, initial, growth, divisor, price):
    def rate():
        return price

    units = initial
    count = 0
    for day in range(n):
        count += units // divisor
        units += growth
    price += 1
    return count * rate()


def cases():
    order = (443, 11, 1, 8, 9)
    return (
        (full_packs, (411, 20, 7), {}),
        (full_packs, (410, 0, 1, 408), {"price": "ab"}),
        (full_packs, (410, 0, 1, 408), {"price": None}),
        (full_packs, (410, 0, 1, 408.5), {"price": 3}),
        (full_packs, (418, 14, 2), {"divisor": None}),
        (full_packs, (0, 14, 2), {"divisor": None}),
        (full_packs, (410, 0, 1, 408, 1), {}),
        (full_packs, (419, 0, 0.1), {"divisor": 2, "price": 1}),
        (sixes, (547, 1550, 2, 11), {}),
        (sixes, (440, 319.5, 1, 11), {}),
        (sixes, (417, 1312, "2", 7), {}),
        (closing_price, order, {}),
        (closing_price, (443, 11, 1, 8), {"price": None}),
        (running_divisor, order, {}),
        (running_divisor, (400, -1, 2, 11, 3), {}),
        (running_divisor, (1, -1, 2, None, 3), {}),
        (squared_count, order, {}),
        (squared_count, (443, 11, 1, 8, 1.5), {}),
        (bundled, order, {}),
        (bundled, (443, 11, 1, 8, 8.5), {}),
        (revised, order, {}),
        (revised, (443, 11, 1, 8, None), {}),
    )
