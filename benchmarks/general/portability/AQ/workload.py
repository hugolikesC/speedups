"""Storefront price cards from stock and promotion snapshots."""

from random import Random


def compute(row):
    if not row[1]:
        return (0, 0, 0)
    regular = row[5]
    if row[2] - row[3] < row[4]:
        return (1, regular, 0)

    fixed = row[6]
    rate = row[7]
    if not fixed and not rate:
        return (2, regular, 0)

    # Round the discount to the nearest cent, with half cents rounded up.
    price = fixed or regular
    if rate:
        discount = (regular * rate + 5000) // 10000
        price = min(price, regular - discount)
    price = max(price, row[8])
    return (2, price, regular if price < regular else 0)


def special(rows, requests):
    """Quote the batch in one pass without a per-row function call."""
    cards = []
    emit = cards.append
    for r in rows:
        if not r[1]:
            emit((0, 0, 0))
            continue
        regular = r[5]
        if r[2] - r[3] < r[4]:
            emit((1, regular, 0))
            continue
        price = r[6] or regular
        rate = r[7]
        if rate:
            # A half-cent tie in the amount payable goes to the lower cent.
            candidate = (regular * (10000 - rate) + 4999) // 10000
            if candidate < price:
                price = candidate
        if price < regular and price < r[8]:
            price = r[8]
        emit((2, price, regular if price < regular else 0))
    return tuple(cards)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def choose(options):
        return options[draw(len(options))]

    ids = list(range(256))
    for end in range(len(ids) - 1, 0, -1):
        other = draw(end + 1)
        ids[end], ids[other] = ids[other], ids[end]
    live = ids[:16]
    catalog = []
    for i in range(256):
        pack = choose((1, 1, 2, 3, 4, 6, 12))
        stock = draw(20 * pack + 1)
        held = draw(min(stock, 4 * pack) + 1)
        regular = 100 * (6 + draw(94)) + choose((0, 49, 95, 99))
        fixed = regular - (50 + draw(450)) if draw(4) == 0 else 0
        rate = choose((0, 0, 0, 500, 1000, 1500, 2000))
        floor = regular * (55 + draw(36)) // 100
        catalog.append((10000 + i, int(i in live), stock, held, pack,
                        regular, fixed, rate, floor))

    # A full catalog refresh followed by checkout and stock activity.
    ordinary = catalog.copy()
    current = catalog.copy()
    for _ in range(256):
        i = choose(live)
        card = list(current[i])
        stock, held, pack = card[2:5]
        event = draw(16)
        if event == 0:
            card[7] = choose((0, 500, 1000, 1500, 2500))
        elif event < 8 and stock - held >= pack:
            card[3] += pack
        elif held:
            units = min(pack, held)
            card[3] -= units
            if event >= 10:
                card[2] -= units
        else:
            card[2] += (1 + draw(5)) * pack
        current[i] = tuple(card)
        ordinary.append(current[i])

    # The clearance event opens much more of the catalog. A second
    # markdown pass applies deeper discounts to the remaining stock.
    clearance = set(ids[:224])
    adverse = []
    for wave in range(2):
        for i, row in enumerate(catalog):
            sku, _, stock, held, pack, regular, _, _, floor = row
            fixed = regular * (85 - 15 * wave - draw(15)) // 100
            rate = 500 * (1 + 3 * wave + draw(6))
            adverse.append((sku, int(i in clearance), stock, held, pack,
                            regular, fixed, rate, floor))

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
