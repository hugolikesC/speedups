"""Compare cross-branch sales of interchangeable bicycle front wheels."""


SOURCE = "sum(lot[1] * order[2] * (order[3] - lot[3] - box[3] - rate[2] - rate[3] * (lot[2] + box[2])) for order in orders for lot in lots if lot[0] != order[0] for rate in rates if rate[0] == order[1] for box in boxes if box[0] == lot[0])"


def direct(data):
    orders = data["orders"]
    lots = data["lots"]
    rates = data["rates"]
    boxes = data["boxes"]
    return sum(
        lot[1] * order[2] * (
            order[3] - lot[3] - box[3] - rate[2] - rate[3] * (lot[2] + box[2])
        )
        for order in orders
        for lot in lots if lot[0] != order[0]
        for rate in rates if rate[0] == order[1]
        for box in boxes if box[0] == lot[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (bound * state) >> 64

    shops = min(n, 32, max(2, n // 4))
    zones = min(6, (shops + 1) // 2)
    offset = draw(zones)
    region = tuple((shop + offset) % zones for shop in range(shops))

    # Cover each shop before adding irregular repeat orders and deliveries.
    orders = []
    for i in range(n):
        shop = i if i < shops else draw(shops)
        orders.append((shop, region[shop], 1 + draw(4), 5200 + draw(3201)))

    lots = []
    for i in range(max(shops, (n + 1) // 2)):
        shop = i if i < shops else draw(shops)
        lots.append((shop, 1 + draw(12), 9 + draw(8), 3000 + draw(3501)))

    # Lightweight cartons cost more to purchase but reduce freight.
    boxes = []
    for i in range(min(n, 2 * shops)):
        style, shop = divmod(i, shops)
        boxes.append((shop, style, 2 + 2 * style + draw(2), 380 - 45 * style + draw(40)))

    # Higher fixed fees buy lower rates per unit of weight.
    rates = []
    for i in range(min(n, 3 * zones)):
        plan, zone = divmod(i, zones)
        fixed = 180 + 60 * plan + 35 * zone + draw(50)
        rates.append((zone, plan, fixed, 18 - 4 * plan + draw(4)))

    return {
        "orders": tuple(orders),
        "lots": tuple(lots),
        "rates": tuple(rates),
        "boxes": tuple(boxes),
    }
