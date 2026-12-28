"""Find the earliest recorded storefront display of each reported price."""

from random import Random


def project(row):
    minute = row[0]
    shown = row[2] if row[3] <= minute < row[4] else row[1]
    return shown + row[5]


def special(rows, requests):
    first = {}
    remember = first.setdefault
    for i, (minute, regular, offer, start, stop, correction) in enumerate(rows):
        price = offer if start <= minute < stop else regular
        remember(price + correction, i)
    return tuple(first.get(wanted, -1) for wanted in requests)


def _corrections(pick, size):
    # Two short manual adjustments, one in each half of the history.
    adjustments = [0] * size
    for offset in (0, size // 2):
        start = offset + pick(size // 2 - 7)
        length = 2 + pick(7)
        change = (-100, -50, 25, 50)[pick(4)]
        adjustments[start:start + length] = [change] * length
    return adjustments


def _reports(pick, rows, base, count):
    # Use the catalog's two raw price fields as advertised quotes. Some
    # reports include an extra credit or refer to a past catalog price.
    reports = [base + 1000]
    for _ in range(count - 1):
        quote = rows[pick(len(rows))][1 + pick(2)]
        if pick(5) == 0:
            quote -= 1 + pick(100)
        reports.append(quote)
    return tuple(reports)


def _regular_weekly_prices(pick, base):
    rows = []
    changes = _corrections(pick, 14 * 96)
    for day in range(14):
        regular = base + 100 * (day // 7)
        offer = regular - 100 * (2 + pick(5))
        start = day * 1440 + 15 * (24 + pick(32))
        stop = start + 15 * (8 + pick(24))
        for slot in range(96):
            minute = day * 1440 + slot * 15
            rows.append((minute, regular, offer, start, stop, changes[len(rows)]))
    return tuple(rows), _reports(pick, rows, base, 52 + pick(17))


def _flash_sale(pick, base):
    rows = []
    changes = _corrections(pick, 1440)
    for hour in range(24):
        start = hour * 60 + pick(20)
        stop = start + 15 + pick(25)
        for slot in range(60):
            if slot % 3 == 0:
                regular = base + pick(601) - 300
                offer = regular - 50 - pick(251)
            minute = hour * 60 + slot
            rows.append((minute, regular, offer, start, stop, changes[minute]))
    return tuple(rows), _reports(pick, rows, base, 12 + pick(9))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    base = 2499 + 100 * pick(16)
    return {"ordinary": _regular_weekly_prices(pick, base),
            "adverse": _flash_sale(pick, base)}
