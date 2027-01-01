"""Check exact function names and lines among nearly identical headers."""


def cases():
    cartons = (
        b"def carton_costs(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 3*i\n"
        b"    return s\n"
        b"\n"
        b"def carton_cost(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 3*i + 1\n"
        b"    return s\n"
        b"unit = 'cents'\n"
    )
    zones = (
        b"# Dispatch notes for a regular delivery route.\n" * 120
        + b"def delivery_zone_a(n):\n"
        b"    return 2*n\n"
        b"\n"
        b"def delivery_zone_b(n):\n"
        b"    s = 6\n"
        b"    for i in range(n):\n"
        b"        s += 2*i + 1\n"
        b"    return s\n"
        b"\n"
        b"def delivery_zone_c(n):\n"
        b"    return 4*n\n"
    )
    pallets = (
        b"def pallet_fee_1(n):\n"
        b"    return n\n"
        b"\n"
        b"def pallet_fee_10(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 10*i\n"
        b"    return s\n"
        b"\n"
        b"def pallet_fee_11(n):\n"
        b"    return 11*n\n"
        + b"# Each pallet has a separate collection ticket.\n" * 128
    )
    routes = (
        b"unit = 'minutes'\n"
        b"def route_time_local(n):\n"
        b"    def route_time(n):\n"
        b"        return 3*n\n"
        b"    return route_time(n) + 2\n"
        b"\n"
        b"def route_time(n):\n"
        b"    s = 1\n"
        b"    for i in range(n):\n"
        b"        s += i + 2\n"
        b"    return s"
    )
    fares = (
        b"def fare_total_peak(n):\r\n"
        b"    s = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        s += 4*i\r\n"
        b"    return s\r\n"
        b"\r\n"
        b"def fare_total(n):\r\n"
        b"    return 3*n\r\n"
    )
    return (
        (cartons, 7, "carton_cost"),
        (cartons, 1, "carton_cost"),
        (zones, 124, "delivery_zone_b"),
        (zones, 124, "delivery_zone_c"),
        (pallets, 4, "pallet_fee_10"),
        (pallets, 1, "pallet_fee_10"),
        (routes, 7, "route_time"),
        (routes, 3, "route_time"),
        (fares, 1, "fare_total_peak"),
        (fares, 7, "fare_total_peak"),
    )
