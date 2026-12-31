"""Exact shipping cost for the four fixed furniture tables."""


def solve(data):
    tariffs = data["tariffs"]
    deliveries = data["deliveries"]
    lines = data["order_lines"]
    cartons = data["cartons"]
    if not tariffs or not deliveries or not lines or not cartons:
        return 0

    # Every matching rate contributes another copy of packing and wrapping.
    rates = {}
    for zone, base, kilo, stair in tariffs:
        count, fixed, weight, flight = rates.get(zone, (0, 0, 0, 0))
        rates[zone] = count + 1, fixed + base, weight + kilo, flight + stair

    orders = {}
    for order, zone, floors, lift in deliveries:
        rate = rates.get(zone)
        if rate is None:
            continue
        count, fixed, weight, flight = rate
        fixed += flight * floors * (1 - lift)
        previous = orders.get(order)
        if previous is not None:
            count += previous[0]
            fixed += previous[1]
            weight += previous[2]
        orders[order] = count, fixed, weight
    if not orders:
        return 0

    # Hold one run in locals. A later run of that SKU resumes its totals.
    packs = {}
    active = None
    for sku, copies, kg, material in cartons:
        if sku != active:
            if active is not None:
                packs[active] = boxes, mass, packing
            boxes, mass, packing = packs.get(sku, (0, 0, 0))
            active = sku
        boxes += copies
        mass += copies * kg
        packing += copies * material
    packs[active] = boxes, mass, packing

    total = 0
    for order, sku, units, wrap in lines:
        cost = orders.get(order)
        if cost is None:
            continue
        pack = packs.get(sku)
        if pack is None:
            continue
        count, fixed, weight = cost
        boxes, mass, packing = pack
        if count == 1:
            total += units * (packing + boxes * (fixed + wrap) + mass * weight)
        else:
            total += units * (count * (packing + boxes * wrap) + boxes * fixed + mass * weight)
    return total
