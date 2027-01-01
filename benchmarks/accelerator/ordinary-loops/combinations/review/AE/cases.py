"""Check which values are read when a pack size, increment or price changes.

A sampled width first affects the next division. Assignment order determines
when a new increment takes effect. A running value or loop index can replace
the original price.
"""


def fixed_pitch(n, start, pitch, price):
    amount = start
    packs = 0
    for t in range(n):
        packs += amount // pitch
        amount += pitch
    return packs * price


def sampled_pitch(n, start, pitch, sample, growth):
    amount = start
    packs = 0
    for t in range(n):
        packs += (amount + 1) // pitch
        if t == sample:
            pitch = amount
        amount += growth
    return packs * 3


def change_before(n, start, step, switch, replacement):
    amount = start
    packs = 0
    for t in range(n):
        packs += amount // 7
        if t == switch:
            step = replacement
        amount += step
    return packs * 4


def change_after(n, start, step, switch, replacement):
    amount = start
    packs = 0
    for t in range(n):
        packs += amount // 7
        amount += step
        if t == switch:
            step = replacement
    return packs * 4


def opening_price(n, price, growth, width):
    quote = price
    lots = 2
    for t in range(n):
        lots += (quote + 3) // width
        quote += growth
    return lots * price


def closing_price(n, price, growth, width):
    quote = price
    lots = 2
    for t in range(n):
        lots += (quote + 3) // width
        quote += growth
    return lots * quote


def indexed_price(n, start, step, width, price):
    amount = start
    packs = 1
    for price in range(n):
        packs += amount // width
        amount += step
    return packs * price


def indexed_growth(n, start, step, width):
    amount = start
    packs = 0
    for step in range(n):
        packs += amount // width
        amount += step
    return packs * 2


def cases():
    return [
        (fixed_pitch, (600, 13, 11, 2), {}),
        (fixed_pitch, (413, -3, 8, 5), {}),
        (sampled_pitch, (600, 13, 11, 385, 11), {}),
        (sampled_pitch, (386, -385, 13, 385, 1), {}),
        (sampled_pitch, (387, -385, 13, 385, 1), {}),
        (change_before, (512, 0, 7, 510, 0), {}),
        (change_after, (512, 0, 7, 510, 0), {}),
        (change_before, (400, 9, 1, 399, None), {}),
        (change_after, (400, 9, 1, 399, None), {}),
        (change_after, (401, 9, 1, 399, None), {}),
        (opening_price, (2, 6, 1, 4), {}),
        (closing_price, (2, 6, 1, 4), {}),
        (opening_price, (405, 810, -2, 4), {}),
        (closing_price, (405, 810, -2, 4), {}),
        (closing_price, (721, 17, 3, 9), {}),
        (indexed_price, (0, 11, 3, 6), {"price": 37}),
        (indexed_price, (1, 11, 3, 6), {"price": 37}),
        (indexed_price, (710, 11, 3, 6), {"price": 37}),
        (indexed_growth, (501, 11, 1, 6), {}),
        (indexed_growth, (501, 11, 37, 6), {}),
    ]
