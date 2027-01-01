"""Check signed pack counts at both ends of a run.

Python floors negative quotients. A one-unit change to the padding or a
move before charging can add or remove a whole pack. A zero width raises
only when the loop reaches the division, even if the final price is zero.
"""


def quote(n, initial, change, padding, width, price):
    stock = initial
    packs = 0
    for t in range(n):
        packs += (stock + padding) // width
        stock += change
    return packs * price + 7


def drawdown(n, initial, withdrawal, width, price):
    stock = initial
    packs = -3
    for t in range(n):
        packs += stock // width
        stock -= withdrawal
    return packs * price - 11


def sleeves(n, initial, change):
    stock = initial
    packs = 0
    for t in range(n):
        packs += (stock + 7) // 8
        stock += change
    return packs * 5


def charge_after_move(n, initial, change, padding, width, price):
    stock = initial
    packs = 0
    for t in range(n):
        stock += change
        packs += (stock + padding) // width
    return packs * price + 7


def shrinking_width(n, initial, change, width, price):
    stock = initial
    packs = 0
    for t in range(n):
        packs += stock // width
        stock += change
        width -= 1
    return packs * price


def settle_remainder(n, initial, change, width, price):
    stock = initial
    packs = 0
    for t in range(n):
        packs += stock // width
        stock += change
    return packs * price + stock % width


def cases():
    return [
        (quote, (385, -9, 1, 9, 385, 4), {}),
        (quote, (386, -9, 1, 9, 385, 4), {}),
        (quote, (385, -9, 1, 8, 385, 4), {}),
        (quote, (511, 376, -5, -17, 12, -3), {}),
        (quote, (513, -7, 0, -5, 6, 7), {}),
        (quote, (401, -40, 3), {"padding": 4, "width": -5, "price": 9}),
        (quote, (415, 19, 1, -2, 2.0, 3), {}),
        (quote, (0, 10, 4, -1, 0, 6), {}),
        (quote, (385, 1, 0, 0, 0, 0), {}),
        (drawdown, (601, 600, 1, 1, 7), {}),
        (drawdown, (602, 600, 1, 7, 5), {}),
        (drawdown, (901, -2400, -6, 24, -8), {}),
        (drawdown, (-2, 0, 3, 0, 5), {}),
        (sleeves, (1, -8, 1), {}),
        (sleeves, (9, -8, 1), {}),
        (sleeves, (769, 768, -1), {}),
        (charge_after_move, (385, -9, 1, 9, 385, 4), {}),
        (shrinking_width, (385, -7, 2, 385, 3), {}),
        (shrinking_width, (386, -7, 2, 385, 3), {}),
        (settle_remainder, (499, 7, -3, 13, 5), {}),
        (settle_remainder, (0, 7, -3, 0, 5), {}),
        (quote, (385, 1, 13, 12, 13, 25), {}),
    ]
