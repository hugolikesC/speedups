"""Dry textile requirements for alternative roller blind specifications."""

SOURCE = "sum(job[2] * job[3] * (job[0] - system[0]) * (job[1] + system[1] * system[2] + system[3]) * (100 * cloth[0] + finish[0] * finish[1] * finish[2]) for job in orders for system in mechanisms for cloth in fabrics for finish in coatings)"


def direct(data):
    orders = data["orders"]
    mechanisms = data["mechanisms"]
    fabrics = data["fabrics"]
    coatings = data["coatings"]
    return sum(
        job[2] * job[3]
        * (job[0] - system[0])
        * (job[1] + system[1] * system[2] + system[3])
        * (100 * cloth[0] + finish[0] * finish[1] * finish[2])
        for job in orders
        for system in mechanisms
        for cloth in fabrics
        for finish in coatings
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")

    # Local integer draws keep the same sequence across Python releases.
    state = (seed + 0x9E3779B9) & 0xFFFFFFFF

    def pick(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    orders = []
    for _ in range(n):
        width = 600 + 5 * pick(241)
        drop = 900 + 10 * pick(151)
        per_room = 1 + pick(3)
        rooms = 1 + pick(12)
        orders.append((width, drop, per_room, rooms))

    mechanisms = []
    for _ in range((n + 7) // 8):
        tube = pick(3)
        circumference = (101, 119, 141)[tube]
        clearance = 28 + 4 * tube + 2 * pick(4)
        mechanisms.append((clearance, circumference, 1 + pick(2), 35 + 5 * pick(5)))

    fabrics = []
    for lot in range((n + 1) // 2):
        shade = pick(8)
        coupon_mg = 1550 + 40 * shade + 5 * pick(161)
        roll_width = (2000, 2200, 2500)[pick(3)]
        fabrics.append((coupon_mg, roll_width, shade, lot))

    coatings = []
    for recipe in range((n + 3) // 4):
        passes = 1 + pick(2)
        wet = 25 + pick(51) if passes == 1 else 15 + pick(26)
        solids = 350 + 10 * pick(41)
        coatings.append((wet, solids, passes, recipe))

    return {"orders": tuple(orders), "mechanisms": tuple(mechanisms),
            "fabrics": tuple(fabrics), "coatings": tuple(coatings)}
