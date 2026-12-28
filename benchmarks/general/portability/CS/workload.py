"""Live chair rental quotes against a seven-day inventory calendar."""

from random import Random


def compute(row):
    start = row[9]
    days = row[10]
    peak = row[start]
    for day in range(start + 1, start + days):
        booked = row[day]
        if booked > peak:
            peak = booked

    available = row[7] - peak
    wanted = row[8]
    if wanted > available:
        return available, wanted - available, 0, 0, 0, 0

    hire = wanted * min(days * row[11], row[12])
    transport = setup = 0
    if row[13]:
        loads = 1 + (wanted - 1) // row[15]
        transport = loads * (row[16] + 4 * row[14] * row[17])
        if row[18]:
            setup = wanted * row[19]
    return available, 0, hire, transport, setup, hire + transport + setup


def special(rows, requests):
    """Use tuple slicing and a built-in maximum for each calendar window."""
    quotes = []
    for row in rows:
        start, days = row[9], row[10]
        peak = row[start] if days == 1 else max(row[start:start + days])
        free = row[7] - peak
        count = row[8]
        if free < count:
            quotes.append((free, count - free, 0, 0, 0, 0))
            continue
        price = days * row[11]
        if price > row[12]:
            price = row[12]
        rental = count * price
        delivery = labor = 0
        if row[13]:
            capacity = row[15]
            trips = (count + capacity - 1) // capacity
            delivery = trips * (row[16] + row[17] * row[14] * 4)
            if row[18]:
                labor = count * row[19]
        quotes.append((free, 0, rental, delivery, labor, rental + delivery + labor))
    return tuple(quotes)


def _listing(draw):
    stock = 10 * (14 + draw(23))
    calendar = [0] * 7
    # Existing reservations take whole days and may overlap.
    for _ in range(5 + draw(6)):
        first = draw(7)
        end = min(7, first + 1 + draw(3))
        quantity = 5 * (2 + draw(12))
        if max(calendar[first:end]) + quantity <= stock:
            for day in range(first, end):
                calendar[day] += quantity

    daily = 100 + 5 * draw(41)
    weekly = daily * (4 + draw(3))
    distance = 1 + draw(40)
    load = 10 * (5 + draw(7))
    base = 1500 + 100 * draw(16)
    mileage = 35 + 5 * draw(10)
    setup_rate = 25 + 5 * draw(16)
    return tuple(calendar) + (stock,), (daily, weekly, distance, load, base, mileage, setup_rate)


def _preview(listing, options):
    inventory, rates = listing
    daily, weekly, distance, load, base, mileage, setup_rate = rates
    wanted, start, days, deliver, setup = options
    return inventory + (wanted, start, days, daily, weekly, deliver, distance,
                        load, base, mileage, setup, setup_rate)


def _edit(options, draw):
    wanted, start, days, deliver, setup = options
    choice = draw(6)
    if choice < 2:
        step = 5 * (1 + draw(4))
        wanted += step if wanted <= step or draw(2) else -step
    elif choice == 2 and days < 7:
        start = (start + 1 + draw(7 - days)) % (8 - days)
    elif choice <= 3 and start < 6:
        days = 1 + (days + draw(6 - start)) % (7 - start)
    elif choice == 4 and deliver:
        setup = 1 - setup
    else:
        deliver = 1 - deliver
    return wanted, start, days, deliver, setup


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    ordinary, adverse = [], []
    for _ in range(20):
        start = draw(7)
        days = 1 + draw(min(3, 7 - start))
        initial = (5 * (6 + draw(27)), start, days, draw(2), draw(2))
        listing = _listing(draw)
        options = initial
        first = _preview(listing, initial)
        ordinary.append(first)
        adverse.append(first)
        for _ in range(8 + draw(6)):
            # Edit one quote or compare the same event at another supplier.
            options = _edit(options, draw)
            ordinary.append(_preview(listing, options))
            adverse.append(_preview(_listing(draw), initial))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
