"""Two synthetic journals of business edits, generated from a local seed."""

from random import Random


_CENTRES = ("ART", "ENG", "OPS", "QA", "SALES")


def _allocate(bill, read):
    """Return the signed journal split for one bill, in integer cents."""
    amount = read(bill + "/cents")
    if type(amount) is not int:
        return None
    if amount == 0:
        return ""
    direct = read(bill + "/direct")
    if type(direct) is str:
        return f"{direct}={amount}"

    pool = read(bill + "/pool")
    weights = []
    if type(pool) is str:
        prefix = "hours/" + pool + "/"
        for centre in _CENTRES:
            hours = read(prefix + centre)
            if type(hours) is int and hours > 0:
                weights.append((centre, hours))
    if not weights:
        return f"HOLD={amount}"

    # Allocate the magnitude first so a credit reverses an equal charge.
    total = sum(weight for _, weight in weights)
    magnitude = abs(amount)
    left = magnitude
    rows = []
    for centre, weight in weights:
        share, remainder = divmod(magnitude * weight, total)
        rows.append([centre, share, remainder])
        left -= share
    # A stable sort resolves equal remainders in centre order.
    for row in sorted(rows, key=lambda r: -r[2])[:left]:
        row[1] += 1
    sign = -1 if amount < 0 else 1
    return ",".join(f"{centre}={share * sign}" for centre, share, _ in rows if share)


def _ledger(rng):
    initial, bills, groups = {}, [], []
    for n in range(6):
        pool = f"T{n}"
        prefix = "hours/" + pool + "/"
        if n:  # The first team's timesheet is still outstanding.
            for centre in _CENTRES:
                initial[prefix + centre] = rng.randint(1, 160)
        group = [f"bill/{len(bills) + i}" for i in range(7)]
        for bill in group:
            initial[bill + "/pool"] = pool
            initial[bill + "/cents"] = rng.randint(2500, 320000)
        initial[group[-1] + "/cents"] *= -1
        initial[group[0] + "/direct"] = rng.choice(_CENTRES)
        bills.extend(group)
        groups.append((prefix, group))

    # A closing worksheet refreshes all visible splits after each correction.
    frames = [({}, bills.copy())]
    for prefix, group in groups:
        amount = group[2] + "/cents"
        adjustment = rng.choice((-1, 1)) * rng.randint(1, 1800)
        frames.append(({amount: initial[amount] + adjustment}, bills.copy()))
        frames.append(({group[1] + "/direct": rng.choice(_CENTRES)}, bills.copy()))
        timesheet = {prefix + c: rng.randint(1, 160) for c in _CENTRES}
        timesheet[prefix + rng.choice(_CENTRES)] = None
        frames.append((timesheet, bills.copy()))
        frames.append(({group[0] + "/direct": None}, bills.copy()))
    return initial, frames


def _price(order, read):
    """Quote a whole order before tax and freight. All prices are in cents."""
    items = read(order + "/items")
    if type(items) is not str:
        return None
    trade = read(order + "/trade") == 1
    subtotal = 0
    for sku in items.split():
        qty = read(order + "/" + sku)
        unit = read("trade/" + sku) if trade else None
        if unit is None:
            unit = read("list/" + sku)
        if type(qty) is not int or qty <= 0 or type(unit) is not int or unit < 0:
            return None
        if qty >= 12:
            pack = read("pack/" + sku)
            if type(pack) is int and 0 <= pack < unit:
                unit = pack
        subtotal += qty * unit

    code = read(order + "/coupon")
    if type(code) is str:
        minimum = read("minimum/" + code)
        if type(minimum) is int and subtotal >= minimum:
            rate = read("bps/" + code)
            if type(rate) is int and 0 <= rate <= 10000:
                # Round the discount once, with half cents rounded up.
                subtotal -= (subtotal * rate + 5000) // 10000
    return subtotal


def _orders(rng):
    initial = {"minimum/SAVE": 15000, "bps/SAVE": 500,
               "minimum/PLUS": 90000, "bps/PLUS": 1200}
    catalogue = [f"P{i:02}" for i in range(48)]
    for i, sku in enumerate(catalogue):
        unit = rng.randint(100, 4800)
        initial["list/" + sku] = unit
        if i % 3:
            initial["trade/" + sku] = unit * 93 // 100
        if i % 4:
            initial["pack/" + sku] = unit * 86 // 100

    quantities = (1, 2, 3, 4, 6, 8, 12, 24)
    orders = [f"order/{i}" for i in range(72)]
    baskets = {}
    for order in orders:
        items = rng.sample(catalogue, rng.randint(3, 8))
        baskets[order] = items
        initial[order + "/items"] = " ".join(items)
        if rng.randrange(2):
            initial[order + "/trade"] = 1
        if rng.randrange(3) == 0:
            initial[order + "/coupon"] = rng.choice(("SAVE", "PLUS"))
        for sku in items:
            initial[order + "/" + sku] = rng.choice(quantities)

    frames = []
    for _ in range(6):
        # A quote queue normally contains only carts with new submissions.
        for _ in range(10):
            queue = rng.sample(orders, 8)
            delta = {}
            for order in queue:
                items = baskets[order]
                kind = rng.randrange(8)
                if kind == 0:
                    delta[order + "/coupon"] = rng.choice(("SAVE", "PLUS", None))
                    continue
                pos = rng.randrange(len(items))
                if kind == 1:
                    delta[order + "/" + items[pos]] = None
                    items[pos] = rng.choice([s for s in catalogue if s not in items])
                    delta[order + "/items"] = " ".join(items)
                delta[order + "/" + items[pos]] = rng.choice(quantities)
            frames.append((delta, queue))

        # A trade price revision and coupon update refresh all open quotes.
        revision = {"minimum/SAVE": rng.randint(100, 300) * 100}
        for sku in rng.sample(catalogue, 8):
            unit = initial["list/" + sku]
            price = unit * rng.randint(82, 97) // 100
            revision["trade/" + sku] = price if rng.randrange(3) else None
        frames.append((revision, orders.copy()))
    return initial, frames


def cases(seed):
    """Yield two independent sets of mutable inputs in a stable order."""
    rng = Random(seed)
    yield "d-cost-allocation", _allocate, *_ledger(rng)
    yield "d-order-prices", _price, *_orders(rng)
