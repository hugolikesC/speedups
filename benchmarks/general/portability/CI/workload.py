"""Reconcile quoted cart lines from storefront clients with mixed settings."""

from random import Random


def compute(row):
    quantity = row[3]
    unit = row[4]
    subtotal = quantity * unit
    offer = row[5]
    if offer == 0:
        discount = 0
    elif offer == 1:
        percent_bps = row[6]
        if row[7]:
            discount = ((unit * percent_bps + 5000) // 10000) * quantity
        else:
            discount = (subtotal * percent_bps + 5000) // 10000
    elif offer == 2:
        discount = min(subtotal, row[6])
    else:
        discount = (quantity // row[6]) * unit

    discounted = subtotal - discount
    rate = row[8]
    if rate == 0:
        return subtotal, discount, discounted, 0, discounted
    if row[9]:
        divisor = 10000 + rate
        tax = (discounted * rate + divisor // 2) // divisor
        return subtotal, discount, discounted - tax, tax, discounted
    tax = (discounted * rate + 5000) // 10000
    return subtotal, discount, discounted, tax, discounted + tax


def special(rows, requests):
    """Fused scalar pricing pass for raw device batches."""
    out = []
    for _, _, _, qty, unit, offer, value, by_unit, rate, included in rows:
        listed = unit * qty
        if offer == 0:
            off = 0
        elif offer == 1:
            if by_unit:
                off = qty * ((unit * value + 5000) // 10000)
            else:
                off = (listed * value + 5000) // 10000
        elif offer == 2:
            off = value if value < listed else listed
        else:
            off = unit * (qty // value)

        amount = listed - off
        if not rate:
            out.append((listed, off, amount, 0, amount))
        elif included:
            base = 10000 + rate
            tax = (amount * rate + base // 2) // base
            out.append((listed, off, amount - tax, tax, amount))
        else:
            tax = (amount * rate + 5000) // 10000
            out.append((listed, off, amount, tax, amount + tax))
    return tuple(out)


def _batch(rng, sale):
    def draw(stop):
        return int(rng.random() * stop)

    # Price lists quote the displayed unit amount, in cents.
    catalog = []
    for sku in range(1, 1 + (512 if sale else 64)):
        unit = 100 * (1 + draw(200)) + (0, 49, 95, 99)[draw(4)]
        campaign = draw(4)
        if campaign < 2:
            offer, value = 0, 0
        elif campaign == 2:
            offer, value = 1, (500, 1000, 1250, 1500, 2000)[draw(5)]
        else:
            offer, value = 3, 2 + draw(3)
        catalog.append((sku, unit, offer, value))

    # Sixteen device profiles combine two independent flags and four rates.
    rows = []
    for device in range(16):
        by_unit = device % 2
        included = (device // 2) % 2
        rate = (0, 500, 825, 1600)[device // 4]
        for seq in range(24):
            sku, unit, offer, value = catalog[draw(len(catalog))]
            qty = 1 if draw(10) < 6 else 2 + draw(5)
            # A customer voucher replaces the product campaign.
            if draw(3 if sale else 10) == 0:
                offer, value = 2, 100 * (1 + draw(20))
            rows.append((device, seq, sku, qty, unit, offer, value, by_unit,
                         rate, included))
    if sale:
        # Round-robin draining of backlogged device queues.
        rows.sort(key=lambda row: row[1])
    return tuple(rows), ()


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _batch(rng, False), "adverse": _batch(rng, True)}
