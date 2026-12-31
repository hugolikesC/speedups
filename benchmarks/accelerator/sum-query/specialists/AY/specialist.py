"""Exact on-site time for the four-table parcel locker comprehension."""


def _profiles(rows):
    # With unique IDs the input rows supply all three sums directly.
    index = {row[0]: row for row in rows}
    if len(index) == len(rows):
        return index, True
    index.clear()
    for key, x, y, z in rows:
        entry = index.get(key)
        if entry is None:
            index[key] = [1, x, y, z]
        else:
            entry[0] += 1
            entry[1] += x
            entry[2] += y
            entry[3] += z
    return index, False


def _route_totals(lockers, controllers):
    panels, unique = _profiles(controllers)
    routes = {}
    active = None
    for route, model, drops, pickups in lockers:
        panel = panels.get(model)
        if panel is None:
            continue
        if route != active:
            if active is not None:
                routes[active] = stops, delivered, collected, seconds
            # A route may return after unrelated rows in any order.
            stops, delivered, collected, seconds = routes.get(route, (0, 0, 0, 0))
            active = route

        count, login, opening, retrieval = panel
        seconds += login + drops * opening + pickups * retrieval
        if unique:
            stops += 1
            delivered += drops
            collected += pickups
        else:
            stops += count
            delivered += drops * count
            collected += pickups * count
    if active is not None:
        routes[active] = stops, delivered, collected, seconds
    return routes


def solve(data):
    duties = data["duties"]
    lockers = data["lockers"]
    couriers = data["couriers"]
    controllers = data["controllers"]
    if not duties or not lockers or not couriers or not controllers:
        return 0

    routes = _route_totals(lockers, controllers)
    if not routes:
        return 0
    riders, unique = _profiles(couriers)
    total = 0
    for route, code, runs, audit in duties:
        summary = routes.get(route)
        if summary is None:
            continue
        rider = riders.get(code)
        if rider is None:
            continue
        stops, delivered, collected, seconds = summary
        count, drop, pickup, setup = rider
        if not unique:
            # Every matching courier incurs the audit and controller charges.
            audit *= count
            seconds *= count
        total += runs * (seconds + stops * (audit + setup)
                         + delivered * drop + collected * pickup)
    return total
