"""Shipping budget for deliveries of flat-pack furniture."""


SOURCE = "sum(item[2] * carton[1] * (carton[3] + item[3] + rate[1] + rate[2] * carton[2] + rate[3] * delivery[2] * (1 - delivery[3])) for delivery in deliveries for rate in tariffs if rate[0] == delivery[1] for item in order_lines if item[0] == delivery[0] for carton in cartons if carton[0] == item[1])"


def direct(data):
    deliveries = data["deliveries"]
    tariffs = data["tariffs"]
    order_lines = data["order_lines"]
    cartons = data["cartons"]
    return sum(
        item[2] * carton[1] * (
            carton[3] + item[3] + rate[1] + rate[2] * carton[2]
            + rate[3] * delivery[2] * (1 - delivery[3])
        )
        for delivery in deliveries
        for rate in tariffs if rate[0] == delivery[1]
        for item in order_lines if item[0] == delivery[0]
        for carton in cartons if carton[0] == item[1]
    )


def generate(seed, n):
    """Build a catalogue of carton types and a manifest of n order lines."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 order lines")
    state = seed & ((1 << 64) - 1)

    def draw(stop):
        # Integer arithmetic fixes the draw sequence across Python versions.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * stop) >> 64

    zones = min(8, (n + 11) // 12)
    # Zone, per-carton charge, price per kg and price per stair flight.
    tariffs = tuple(
        (zone, 450 + 135 * zone + draw(75), 16 + 3 * zone + draw(5), 95 + draw(51))
        for zone in range(zones)
    )

    products = max(1, n // 4)
    cartons = []
    for sku in range(products):
        kinds = min(n // products, 2 + draw(2))
        for kind in range(kinds):
            # A large panel pack and possibly several smaller accessory packs.
            copies = 1 if kind == 0 else 1 + draw(2)
            kg = 14 + draw(17) if kind == 0 else 3 + draw(10)
            cartons.append((sku, copies, kg, 75 + 4 * kg + draw(36)))

    deliveries = []
    order_lines = []
    while len(order_lines) < n:
        order = len(deliveries)
        flights = (0, 0, 0, 1, 1, 2, 3, 4, 5, 6)[draw(10)]
        lift = int(flights > 0 and draw(10) < min(9, 2 * flights))
        deliveries.append((order, draw(zones), flights, lift))
        count = min(1 + draw(4), products, n - len(order_lines))
        # Products are arranged in coordinated ranges in the catalogue.
        start = draw(products - count + 1)
        for sku in range(start, start + count):
            units = (1, 1, 1, 2, 3)[draw(5)]
            wrap = (0, 0, 0, 95, 170)[draw(5)]
            order_lines.append((order, sku, units, wrap))

    return {
        "deliveries": tuple(deliveries),
        "tariffs": tariffs,
        "order_lines": tuple(order_lines),
        "cartons": tuple(cartons),
    }
