"""Exact concert promotion totals for the fixed BU join tree."""


def _leaf(rows):
    totals = {}
    get = totals.get
    for weight, key, _, _ in rows:
        count, points = get(key, (0, 0))
        totals[key] = count + 1, points + weight
    return totals


def _catalogue(items, variants):
    by_sku = _leaf(variants).get
    tours = {}
    get = tours.get
    for weight, tour, sku, _ in items:
        options = by_sku(sku)
        if options is not None:
            count, points = get(tour, (0, 0))
            tours[tour] = count + options[0], points + weight * options[1]
    return tours


def _offers(shows, venues, tours):
    venue_get = _leaf(venues).get
    tour_get = tours.get
    offers = {}
    get = offers.get
    for weight, show, venue, tour in shows:
        places = venue_get(venue)
        if places is None:
            continue
        items = tour_get(tour)
        if items is None:
            continue
        count, points = get(show, (0, 0))
        offers[show] = (count + places[0] * items[0],
                        points + weight * places[1] * items[1])
    return offers


def solve(tables, edges, group):
    """Group complete order and merchandise choices by sales outlet."""
    orders, shows, venues, items, variants = tables
    if not all(tables):
        return ()
    if len(orders) == len(shows) == len(venues) == len(items) == len(variants) == 1:
        (order,), (show,), (venue,), (item,), (variant,) = tables
        if (order[1] != show[1] or show[2] != venue[1]
                or show[3] != item[1] or item[2] != variant[1]):
            return ()
        return ((order[2], 1, order[0] * show[0] * venue[0] * item[0] * variant[0]),)

    tours = _catalogue(items, variants)
    if not tours:
        return ()
    offers = _offers(shows, venues, tours)
    if not offers:
        return ()

    outlets = {}
    outlet_get = outlets.get
    if len(offers) == 1:
        # One matching show makes both multipliers constant by outlet.
        (selected, (choices, points)), = offers.items()
        for quantity, show, outlet, _ in orders:
            if show == selected:
                count, signed = outlet_get(outlet, (0, 0))
                outlets[outlet] = count + 1, signed + quantity
        return tuple((k, outlets[k][0] * choices, outlets[k][1] * points)
                     for k in sorted(outlets))

    # Update two running totals in place per outlet. Zero points are valid.
    offer_get = offers.get
    for quantity, show, outlet, _ in orders:
        offer = offer_get(show)
        if offer is not None:
            bucket = outlet_get(outlet)
            if bucket is None:
                outlets[outlet] = [offer[0], quantity * offer[1]]
            else:
                bucket[0] += offer[0]
                bucket[1] += quantity * offer[1]
    return tuple((outlet, *outlets[outlet]) for outlet in sorted(outlets))
