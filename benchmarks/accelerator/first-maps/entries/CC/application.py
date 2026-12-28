"""Convert five warehouse balances for a catalog product into individual units."""


def label():
    return "Net catalog stock across five warehouses"


def unique(seed, n):
    packs = (1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 36, 48)
    records = []
    first = (seed - 1) * 8192 + 1
    for sku in range(first, first + n):
        pack = packs[sku % len(packs)]
        balances = []
        for site in range(5):
            stock = (sku * (37 + 6 * site) + 101 * site) % 1000
            booked = (sku * (61 + 8 * site) + 157 * site + seed) % 801
            balances.append(b"%03d/%03d" % (stock, booked))
        records.append(b"P%013d|%02d|" % (sku, pack) + b" ".join(balances))
    return tuple(records)


def convert(item):
    """Return units on hand less units committed to orders, including backorders."""
    _, pack, balances = item.split(b"|")
    net = 0
    for pair in balances.split():
        stock, booked = pair.split(b"/")
        net += int(stock) - int(booked)
    return net * int(pack)


def fast(items):
    if not items:
        return ()
    separators = bytes.maketrans(b"/ ", b"00")
    totals = dict.fromkeys(items)
    for item in totals:
        # Ten three-digit counts separated by zero form ten base-10000 digits.
        packed = int(item[-39:].translate(separators))
        # Modulo 10001 the digits alternate signs, ending with positive bookings.
        net = 5000 - (packed + 5000) % 10001
        totals[item] = net * int(item[-42:-40])
    if len(totals) == 1:
        return (totals[items[0]],) * len(items)
    if len(totals) == len(items):
        return tuple(totals.values())
    return tuple(map(totals.__getitem__, items))
