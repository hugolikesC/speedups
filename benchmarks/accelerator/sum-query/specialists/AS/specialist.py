"""One-shot valuation of wholesale stationery stock movements."""


def _demand(orders, parts):
    """Net shipments per kit, restricting keys when the parts list is shorter."""
    if len(orders) > len(parts):
        demand = {part[0]: 0 for part in parts}
        missing = None
    else:
        demand = {}
        missing = 0
    get = demand.get
    for _, kit, sent, back in orders:
        old = get(kit, missing)
        if old is not None:
            demand[kit] = old + (sent - back)
    return demand


def _prices(items, parts):
    """Sum packet costs and unit costs separately for each stock code."""
    if len(items) > len(parts):
        prices = {part[1]: (0, 0) for part in parts}
        missing = None
    else:
        prices = {}
        missing = (0, 0)
    get = prices.get
    for code, size, price, rebate in items:
        old = get(code, missing)
        if old is not None:
            unit = price - rebate
            prices[code] = old[0] + size * unit, old[1] + unit
    return prices


def solve(data):
    """Sum the signed cost of all order, component and catalogue matches."""
    orders = data["orders"]
    parts = data["contents"]
    items = data["catalogue"]
    if not orders or not parts or not items:
        return 0

    if len(parts) == 1:
        # A single bridging row needs no hash tables.
        kit, code, packs, loose = parts[0]
        quantity = 0
        for _, key, sent, back in orders:
            if kit == key:
                quantity += sent - back
        if not quantity:
            return 0
        price = 0
        for key, size, cost, rebate in items:
            if code == key:
                price += (packs * size + loose) * (cost - rebate)
        return quantity * price

    total = 0
    if len(parts) >= max(len(orders), len(items)):
        # Both endpoint summaries are small enough to probe from each part.
        shipments = _demand(orders, parts)
        if not any(shipments.values()):
            return 0
        demand = shipments.get
        prices = _prices(items, parts).get
        for kit, code, packs, loose in parts:
            qty = demand(kit)
            if qty:
                pair = prices(code)
                if pair is not None:
                    total += qty * (packs * pair[0] + loose * pair[1])

    elif len(orders) >= len(items):
        # Push prices across the bridge. Consecutive parts share a subtotal,
        # and later runs of the same kit add to its earlier subtotal.
        prices = _prices(items, parts).get
        costs = {}
        lookup = costs.get
        current = parts[0][0]
        subtotal = 0
        for kit, code, packs, loose in parts:
            if kit != current:
                costs[current] = lookup(current, 0) + subtotal
                current = kit
                subtotal = 0
            pair = prices(code)
            if pair is not None:
                subtotal += packs * pair[0] + loose * pair[1]
        costs[current] = lookup(current, 0) + subtotal
        if not any(costs.values()):
            return 0
        for _, kit, sent, back in orders:
            total += (sent - back) * lookup(kit, 0)

    else:
        # Push packet and loose quantities toward the catalogue instead.
        demand = _demand(orders, parts).get
        quantities = {}
        lookup = quantities.get
        for kit, code, packs, loose in parts:
            qty = demand(kit)
            if qty:
                old_packs, old_loose = lookup(code, (0, 0))
                quantities[code] = old_packs + packs * qty, old_loose + loose * qty
        if not quantities:
            return 0
        for code, size, cost, rebate in items:
            pair = lookup(code)
            if pair is not None:
                total += (pair[0] * size + pair[1]) * (cost - rebate)

    return total
