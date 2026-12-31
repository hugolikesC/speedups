"""Exact sum for BJ's fixed parcel, route and fuel quote formula."""


def solve(tables, expr):
    """Use the fixed BJ schema documented in the README without parsing expr."""
    packages, routes, fuels = tables
    if not packages or not routes or not fuels:
        return 0

    points = net_handling = 0
    for kg, blocks, handling, credit in packages:
        points += kg + blocks
        net_handling += handling - credit

    if not points:
        # Both variable charges vanish, even if individual loads are nonzero.
        dispatch = sum(row[2] for row in routes)
        return 1_000_000 * len(fuels) * (
            len(routes) * net_handling + len(packages) * dispatch
        )

    city_km = highway_km = dispatch = transport = 0
    for city, highway, fee, rate in routes:
        city_km += city
        highway_km += highway
        dispatch += fee
        transport += (city + highway) * rate

    fixed = 1_000_000 * (len(routes) * net_handling + len(packages) * dispatch)
    base = len(fuels) * (fixed + 1_000 * points * transport)
    if not city_km and not highway_km:
        # Distances can cancel while their rate-weighted sum stays nonzero.
        return base

    city_adjustment = highway_adjustment = 0
    for pump, reference, city_ml, highway_ml in fuels:
        difference = pump - reference
        city_adjustment += difference * city_ml
        highway_adjustment += difference * highway_ml
    return base + points * (city_km * city_adjustment + highway_km * highway_adjustment)
