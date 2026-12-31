"""Replay custom frame orders with protective packing and volume tariffs."""

SOURCE = "sum(route[3] * (1000000 * (route[0] + order[3] * (route[1] + kit[2] + kit[3])) + order[3] * route[2] * (order[0] + 2 * kit[0]) * (order[1] + 2 * kit[0]) * (order[2] + 2 * kit[1])) for order in orders for kit in kits for route in routes)"


def direct(data):
    orders = data["orders"]
    kits = data["kits"]
    routes = data["routes"]
    return sum(
        route[3] * (
            1000000 * (route[0] + order[3] * (route[1] + kit[2] + kit[3]))
            + order[3] * route[2]
            * (order[0] + 2 * kit[0])
            * (order[1] + 2 * kit[0])
            * (order[2] + 2 * kit[1])
        )
        for order in orders
        for kit in kits
        for route in routes
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")

    # Integer-only local draws make the catalogue reproducible across versions.
    state = (seed % 2147483646 + 1) * 16807 % 2147483647

    def draw(count):
        nonlocal state
        state = state * 16807 % 2147483647
        return count * state // 2147483647

    orders = []
    formats = ((20, 25), (30, 40), (40, 50), (45, 60), (50, 70), (60, 90))
    quantities = (1, 1, 1, 2, 2, 3, 4, 6)
    for _ in range(n):
        border = 2 + draw(6)
        w, h = formats[draw(len(formats))]
        depth = 2 + border // 3 + draw(3)
        orders.append((w + 2 * border, h + 2 * border, depth, quantities[draw(len(quantities))]))

    kits = []
    for _ in range((n + 7) // 8):
        rim, face = 2 + draw(5), 1 + draw(4)
        materials = 60 + 23 * rim + 18 * face + draw(40)
        labour = 130 + 15 * (rim + face) + draw(50)
        kits.append((rim, face, materials, labour))

    routes = []
    for _ in range((n + 3) // 4):
        zone = 1 + draw(6)
        pickup = 200 + 50 * zone + draw(70)
        handling = 65 + draw(95)
        per_cubic_metre = 9000 + 4300 * zone + 100 * draw(25)
        frequency = 1 + draw(10 * (7 - zone))
        routes.append((pickup, handling, per_cubic_metre, frequency))
    return {"orders": tuple(orders), "kits": tuple(kits), "routes": tuple(routes)}
