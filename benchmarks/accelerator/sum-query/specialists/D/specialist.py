"""Exact shipping total for the fixed three-table frame quotation."""


def solve(data):
    orders, kits, routes = data["orders"], data["kits"], data["routes"]
    if not orders or not kits or not routes:
        return 0

    visits = pickups = handling = rate = 0
    for pickup_fee, parcel_fee, cubic_rate, frequency in routes:
        visits += frequency
        pickups += frequency * pickup_fee
        handling += frequency * parcel_fee
        rate += frequency * cubic_rate

    if rate == 0:
        # A cancellation of volume rates leaves all fixed charges intact.
        units = sum(row[3] for row in orders)
        packing = sum(row[2] + row[3] for row in kits)
        volume = 0
    elif len(kits) == 1:
        rim, face, materials, labour = kits[0]
        overhang, thickness = 2 * rim, 2 * face
        packing = materials + labour
        units = volume = 0
        for w, h, d, q in orders:
            units += q
            volume += q * (w + overhang) * (h + overhang) * (d + thickness)
    else:
        # Coefficients of the padded footprint, with and without frame depth.
        units = spans = areas = 0
        depths = walls = cores = 0
        for w, h, d, q in orders:
            span = q * (w + h)
            area = q * w * h
            units += q
            spans += span
            areas += area
            depths += q * d
            walls += span * d
            cores += area * d

        # Factor a common 2 out of both edge and face contributions.
        twice_depths, twice_spans, four_units = 2 * depths, 2 * spans, 4 * units
        packing = padding = 0
        for rim, face, materials, labour in kits:
            packing += materials + labour
            padding += rim * (walls + rim * twice_depths) + face * (
                areas + rim * (twice_spans + rim * four_units)
            )
        volume = len(kits) * cores + 2 * padding

    fixed = len(kits) * (len(orders) * pickups + units * handling)
    return 1_000_000 * (fixed + units * packing * visits) + volume * rate
