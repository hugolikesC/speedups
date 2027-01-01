"""Check pack balances when the opening stock also sets the visit count.

The range captures the original size. A final price can use either that
size or the depleted stock. Negating a numerator can change how a partial
pack rounds, and a zero price cannot suppress a division error.
"""


def credits(size, loss, price):
    stock = size
    balance = -8
    for visit in range(size):
        balance += (stock + 8) // 9
        stock -= loss
    return balance * price + 37


def debit(size, loss, pad, width, price):
    stock = size
    balance = 17
    for visit in range(size):
        balance -= (stock + pad) // width
        stock -= loss
    return balance * price - 29


def opening_price(size, loss, width):
    stock = size
    balance = 17
    for visit in range(size):
        balance -= stock // width
        stock -= loss
    return balance * size - 29


def closing_price(size, loss, width):
    balance = 17
    for visit in range(size):
        balance -= size // width
        size -= loss
    return balance * size - 29


def negate_first(size, loss, pad, width, price):
    stock = size
    balance = 17
    for visit in range(size):
        balance += -(stock + pad) // width
        stock -= loss
    return balance * price - 29


def remove_first(size, loss, pad, width, price):
    stock = size
    balance = 17
    for visit in range(size):
        stock -= loss
        balance -= (stock + pad) // width
    return balance * price - 29


def fee_in_packs(size, loss, pad, width, price):
    stock = size
    balance = 17
    for visit in range(size):
        balance -= (stock + pad) // width
        stock -= loss
    return (balance - 29) * price


def restock(size, gain, width):
    stock = size
    balance = 12
    for visit in range(size):
        balance += stock // width
        stock += gain
    return balance * 7 - 41


def cases():
    return (
        (credits, (0, 3, 7), {}),
        (credits, (387, 1, 7), {}),
        (credits, (701, 2, -4), {}),
        (debit, (493, 3, 4, 5, 11), {}),
        (debit, (501, -1, -5), {"width": 13, "price": -7}),
        (debit, (9, 0, 2, 11, 3), {}),
        (debit, (-2, None, None, 0, 6), {}),
        (debit, (385, 1, 2, 0, 0), {}),
        (debit, (399, 2, 1, 4, 2.5), {}),
        (debit, (17, 1, 3, -4, 5), {}),
        (opening_price, (503, 2, 7), {}),
        (closing_price, (503, 2, 7), {}),
        (opening_price, (8, 1, 2), {}),
        (closing_price, (8, 1, 2), {}),
        (negate_first, (493, 3, 4, 5, 11), {}),
        (remove_first, (493, 3, 4, 5, 11), {}),
        (fee_in_packs, (493, 3, 4, 5, 11), {}),
        (restock, (509, 7, 10), {}),
        (restock, (1, None, 3), {}),
        (restock, (0, None, 0), {}),
        (restock, (False, 1, 2), {}),
    )
