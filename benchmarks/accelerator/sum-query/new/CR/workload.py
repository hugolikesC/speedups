"""Trading days of outstanding clothing orders, weighted by garment count."""

SOURCE = "sum(order[2] * order[3] * (line[2] + line[3]) * (change[2] - change[3]) * (week[1] + week[2] - week[3]) for order in orders for line in sizes if line[0] == order[1] for change in changes if change[0] == order[0] for week in weeks if week[0] >= change[1])"


def direct(data):
    orders = data["orders"]
    sizes = data["sizes"]
    changes = data["changes"]
    weeks = data["weeks"]
    return sum(
        order[2] * order[3] * (line[2] + line[3])
        * (change[2] - change[3]) * (week[1] + week[2] - week[3])
        for order in orders
        for line in sizes if line[0] == order[1]
        for change in changes if change[0] == order[0]
        for week in weeks if week[0] >= change[1]
    )


def generate(seed, n):
    """Generate n carton movements for a retail season of up to 52 weeks."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    state = seed % 2_147_483_646 + 1

    def draw(bound):
        nonlocal state
        state = state * 16807 % 2_147_483_647
        return state * bound // 2_147_483_647

    horizon = min(n, 52)
    weeks = tuple(
        (week, 5, draw(3), int(draw(8) == 0))
        for week in range(1, horizon + 1)
    )

    order_count = (n + 2) // 3
    packs = (order_count + 3) // 4
    sizes = tuple(
        (i // 4, i % 4, 1 + draw(3), draw(3))
        for i in range(min(n, 4 * packs))
    )

    orders = []
    changes = []
    for i in range(order_count):
        number = i + 1
        orders.append((number, i % packs, 1 + draw(8), 1 + draw(4)))
        events = min(3, n - len(changes))
        week = 1 + draw(horizon - events + 1)
        pending = 2 + draw(19)
        changes.append((number, week, pending, 0))

        # Leave room on the calendar for each later delivery.
        for step in range(1, events):
            later = events - step - 1
            week += 1 + draw(min(4, horizon - week - later))
            if later:
                delivered = 1 + draw(pending - 1)
            else:
                delivered = pending if draw(5) else 1 + draw(pending)
            changes.append((number, week, 0, delivered))
            pending -= delivered

    return {
        "orders": tuple(orders),
        "sizes": sizes,
        "changes": tuple(changes),
        "weeks": weeks,
    }
