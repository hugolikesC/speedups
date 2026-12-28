"""Quote an online store basket line from two competing sellers."""

from random import Random


FREE_STANDARD = 7500
UNAVAILABLE = (0, 0, 0, 0, -1)


def compute(row):
    units, mode, fastest = row[0], row[1], row[2]
    best = None
    quote = UNAVAILABLE
    for seller, base in ((1, 3), (2, 11)):
        if row[base] < units:
            continue
        if mode == 0:
            days = row[base + 4]
            if days < 0:
                continue
            fee = 0
        elif mode == 1:
            days = row[base + 5] + 3
            fee = row[base + 6]
        else:
            fee = row[base + 7]
            if fee < 0:
                continue
            days = row[base + 5] + 1

        price = row[base + 3] if units >= row[base + 2] else row[base + 1]
        subtotal = units * price
        if mode == 1 and subtotal >= FREE_STANDARD:
            fee = 0
        total = subtotal + fee
        rank = (days, total) if fastest else (total, days)
        if best is None or rank < best:
            best = rank
            quote = (seller, subtotal, fee, total, days)
    return quote


def special(rows, requests):
    """Process both offers together, selecting the fulfillment mode once."""
    out = []
    for (qty, mode, fast,
         stock1, price1, minimum1, bulk1, pickup1, lead1, ship1, rush1,
         stock2, price2, minimum2, bulk2, pickup2, lead2, ship2, rush2) in rows:
        a = qty * (bulk1 if qty >= minimum1 else price1)
        b = qty * (bulk2 if qty >= minimum2 else price2)
        if mode == 1:
            fee1 = 0 if a >= FREE_STANDARD else ship1
            fee2 = 0 if b >= FREE_STANDARD else ship2
            day1, day2 = lead1 + 3, lead2 + 3
        elif mode == 0:
            fee1 = fee2 = 0
            day1, day2 = pickup1, pickup2
        else:
            fee1, fee2 = rush1, rush2
            day1, day2 = lead1 + 1, lead2 + 1
        ok1 = stock1 >= qty and day1 >= 0 and fee1 >= 0
        ok2 = stock2 >= qty and day2 >= 0 and fee2 >= 0
        if not (ok1 or ok2):
            out.append(UNAVAILABLE)
            continue
        cost1, cost2 = a + fee1, b + fee2
        if not ok1:
            second = True
        elif not ok2:
            second = False
        elif cost1 == cost2:
            second = day2 < day1
        elif day1 == day2:
            second = cost2 < cost1
        else:
            second = day2 < day1 if fast else cost2 < cost1
        if second:
            out.append((2, b, fee2, cost2, day2))
        else:
            out.append((1, a, fee1, cost1, day1))
    return tuple(out)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def offer(base):
        price = base * (90 + pick(21)) // 100
        minimum = (3, 5, 10)[pick(3)]
        bulk = price * (80 + pick(16)) // 100
        pickup = -1 if pick(4) == 0 else pick(4)
        standard = (299, 499, 699, 899)[pick(4)]
        express = -1 if pick(5) == 0 else standard + 400 + pick(601)
        stock = 1 + pick(30) if pick(12) else 0
        return stock, price, minimum, bulk, pickup, pick(5), standard, express

    def listing():
        base = 450 + pick(8051)
        return offer(base) + offer(base)

    catalogue = tuple(listing() for _ in range(48))
    ordinary = []
    for _ in range(256):
        pair = catalogue[pick(48) if pick(2) else pick(8)]
        qty = (1, 1, 1, 1, 2, 2, 3, 5, 10)[pick(9)]
        mode = (0, 1, 1, 1, 2)[pick(5)]
        priority = 1 if pick(4) == 0 else 0
        ordinary.append((qty, mode, priority) + pair)
        if pick(3) == 0:
            ordinary.append((qty, mode, 1 - priority) + pair)

    # A catalogue refresh requests one quote per newly supplied listing.
    adverse = tuple((1 + pick(15), pick(3), pick(2)) + listing()
                    for _ in range(len(ordinary)))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (adverse, ())}
