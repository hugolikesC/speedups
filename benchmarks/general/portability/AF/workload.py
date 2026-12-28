"""Price lookup for products with several production speeds."""

from random import Random


def project(row):
    return 10 * row[0] + row[1]


def special(rows, requests):
    first = {}
    add = first.setdefault
    for i, (sku, tier, group, cents) in enumerate(rows):
        add(10 * sku + tier, i)
    lookup = first.get
    return tuple(lookup(key, -1) for key in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def shuffled(values):
        items = list(values)
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    # Some products need a slower press or extra finishing time.
    fastest = shuffled([1] * 32 + [2] * 48 + [3] * 40 + [4] * 8)
    campaign = set(shuffled(range(128))[:52])
    trade = set(shuffled(range(128))[:80])
    factors = (100, 120, 160, 240, 360)

    sale, member, retail = [], [], []
    catalog = []
    sku = 10000
    for item, top in enumerate(fastest):
        sku += 1 + draw(25)
        catalog.append(sku)
        base = 400 + draw(7601)
        for tier in range(top + 1):
            cents = (base * factors[tier] + 50) // 100
            retail.append((sku, tier, 2, cents))
            if item in trade and tier <= 2:
                member.append((sku, tier, 1, (90 * cents + 50) // 100))
            if item in campaign and tier <= 1:
                sale.append((sku, tier, 0, (80 * cents + 50) // 100))

    rows = tuple(sale + member + retail)
    page = shuffled(catalog)
    compare = tuple(10 * sku + tier for sku in page[:12] for tier in range(5))
    rush = tuple(10 * sku + 4 for sku in page[:60])
    return {"ordinary": (rows, compare), "adverse": (rows, rush)}
