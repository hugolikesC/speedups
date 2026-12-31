"""Closed form for BQ lighting reservations and their quoted costs."""


def solve(tables, expr):
    """Sum the fixed expression documented in README.md over all scenarios."""
    if not all(tables):
        return 0
    bookings, inventory, suppliers, carriers = tables[:4]
    b, i, s, c = len(bookings), len(inventory), len(suppliers), len(carriers)

    if b == i == s == c == 1:
        kits, days, stops, km = bookings[0]
        ready, standby, daily, prep = inventory[0]
        first, extra, inspection, inbound = suppliers[0]
        dispatch, per_km, per_stop, per_kit = carriers[0]
        owned = ready + standby
        cost = (owned * days * daily + standby * prep + inbound
                + (kits - owned) * (first + inspection + (days - 1) * extra)
                + 2 * (dispatch + km * per_km + stops * per_stop + kits * per_kit))
    else:
        kits = days = stops = km = kit_days = 0
        for k, d, t, distance in bookings:
            kits += k
            days += d
            stops += t
            km += distance
            kit_days += k * d

        owned = daily_cost = preparation = 0
        for ready, standby, daily, prep in inventory:
            available = ready + standby
            owned += available
            daily_cost += available * daily
            preparation += standby * prep

        opening = extension = inbound = 0
        for first, extra, inspection, delivery in suppliers:
            opening += first + inspection
            extension += extra
            inbound += delivery

        dispatch = per_km = per_stop = per_kit = 0
        for flat, distance_rate, stop_rate, kit_rate in carriers:
            dispatch += flat
            per_km += distance_rate
            per_stop += stop_rate
            per_kit += kit_rate

        # Sum shortages and shortage-days over all booking/inventory pairs.
        shortage = i * kits - b * owned
        shortage_days = i * kit_days - days * owned
        internal = daily_cost * days + b * preparation
        partner = (b * i * inbound + shortage * opening
                   + (shortage_days - shortage) * extension)
        transport = b * dispatch + km * per_km + stops * per_stop + kits * per_kit
        cost = c * (s * internal + partner) + 2 * i * s * transport

    for unused in tables[4:]:
        cost *= len(unused)
    return cost
