"""Test price switches at two roots, a tangency and the ends of a run.

Strict windows omit both roots. An inclusive window may shrink to one
billable day, even at day zero or the final day. Large scales put crossings
within a tiny fraction of a day of an integer. Rounding them first can lose
a charge. Chained and fractional windows must retain Python's comparisons.
"""


def inside(n, first, last):
    bill = 23
    for day in range(n):
        score = (day - first) * (last - day)
        rate = 13 if score > 0 else -2
        bill += (day + 1) ** 2 * rate
    return bill


def closeout(n, first, last, scale, limit):
    bill = -19
    for day in range(n):
        score = scale * (day - first) * (day - last)
        if score <= limit:
            price = 7 + day
        else:
            price = -3
        bill -= price * (day + 1) ** 2
    return bill


def exact_days(n, center, radius):
    bill = 0
    for day in range(n):
        deviation = day - center
        bill += day + 11 if deviation ** 2 == radius ** 2 else 0
    return bill


def narrow(n, center, scale, shift):
    bill = 0
    for day in range(n):
        distance = scale * (day - center) + shift
        premium = 41 if distance ** 2 < 2 else 0
        bill += premium * (day + 1)
    return bill


def chained(n, first, last):
    bill = 0
    for day in range(n):
        price = 5 if first <= day <= last else 19
        bill += price
    return bill


def cases():
    scale = 999999999999989
    yield inside, (0, 0, 0), {}
    yield inside, (5, 1, 3), {}
    yield inside, (1001, 0, 1000), {}
    yield inside, (512, 255, 256), {}
    yield inside, (513, 40.5, 503.5), {}
    yield closeout, (721, 120, 600, scale, -1), {}
    yield closeout, (721, 120, 600, -scale, 1), {}
    yield closeout, (901, 317, 317, scale), {"limit": 0}
    yield closeout, (901, 317, 317, scale), {"limit": -1}
    yield exact_days, (1, 0, 0), {}
    yield exact_days, (799, 399, 399), {}
    yield exact_days, (800, 800, 0), {}
    yield narrow, (1200, 0, scale, -1), {}
    yield narrow, (1200, 1199, -scale, 1), {}
    yield narrow, (601, 300, scale, 2), {}
    yield chained, (600, 173, 173), {}
