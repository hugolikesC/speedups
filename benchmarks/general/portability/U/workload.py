"""Next-day offers from a store's closing inventory and demand reports."""

from random import Random


def compute(row):
    stock = row[4]
    if stock == 0:
        return (0, 0, 0)

    price = row[2]
    promotion = row[7]
    if promotion:
        offer = (price * (100 - promotion) + 50) // 100
        reason = 2
    else:
        usual = row[6]
        if row[5] >= 3 * usual and stock <= 7 * usual:
            return (price, 0, 3)
        if stock > 14 * usual:
            offer = (9 * price + 5) // 10
            reason = 4
        else:
            offer, reason = price, 1
        rival = row[8]
        if 0 < rival < offer:
            offer, reason = rival, 5

    if offer < price:
        floor = (11 * row[3] + 9) // 10
        if offer < floor:
            offer, reason = floor, 6
    return (offer, price - offer, reason)


def special(rows, requests):
    """Fused pass using tuple unpacking and direct exits for undiscounted stock."""
    replies = []
    append = replies.append
    for _, _, price, cost, stock, demand, usual, promo, rival in rows:
        if not stock:
            append((0, 0, 0))
            continue
        if promo:
            offer = (price * (100 - promo) + 50) // 100
            reason = 2
        elif demand >= 3 * usual and stock <= 7 * usual:
            append((price, 0, 3))
            continue
        elif stock > 14 * usual:
            offer = (price * 9 + 5) // 10
            reason = 4
            if rival and rival < offer:
                offer, reason = rival, 5
        elif 0 < rival < price:
            offer, reason = rival, 5
        else:
            append((price, 0, 1))
            continue
        floor = (cost * 11 + 9) // 10
        if offer < floor:
            offer, reason = floor, 6
        append((offer, price - offer, reason))
    return tuple(replies)


def _season(seed, storewide):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    catalog = []
    for item in range(24):
        price = (8 + below(122)) * 100 - 1
        cost = price * (58 + below(32)) // 100
        usual = 4 + below(33)
        stock = usual * (7 + below(14)) + below(usual)
        arrival = below(7)
        start = 1 + below(20)
        percent = 10 + 5 * below(4)
        catalog.append((price, cost, usual, stock, arrival, start, percent))

    stock = [item[3] for item in catalog]
    rivals = [0] * len(catalog)
    rows = []
    for day in range(1, 22):
        # A rotating set of products is featured during the final week.
        featured = below(24)
        for i, (price, cost, usual, _, arrival, start, percent) in enumerate(catalog):
            if (day - 1) % 7 == arrival:
                stock[i] += 7 * usual
            promo = percent if start <= day < start + 2 else 0
            demand = (usual * (70 + below(61)) + 50) // 100
            if promo:
                demand += usual // 2
            if day > 14 and (i - featured) % 24 < (12 if storewide else 3):
                demand = usual * (4 + below(5))
            stock[i] = max(0, stock[i] - demand)
            if day == 1 or (day > 14 and storewide) or below(4) == 0:
                rivals[i] = 0 if below(5) == 0 else price * (75 + below(36)) // 100
            rows.append((day, i + 1, price, cost, stock[i], demand, usual, promo, rivals[i]))
    return tuple(rows), ()


def cases(seed):
    return {"ordinary": _season(seed, False), "adverse": _season(seed, True)}
