"""Butter purchasing for recurring mixed bakery boxes."""


SOURCE = "sum(order[0] * (order[1] * (pastry[0] + pastry[1] + pastry[2]) + order[2] * (bun[0] + bun[1] + bun[2]) + order[3] * (biscuit[0] + biscuit[1] + biscuit[2])) * pastry[3] * bun[3] * biscuit[3] for order in subscriptions for pastry in pastries for bun in buns for biscuit in biscuits)"


def direct(data):
    subscriptions = data["subscriptions"]
    pastries = data["pastries"]
    buns = data["buns"]
    biscuits = data["biscuits"]
    return sum(order[0] * (order[1] * (pastry[0] + pastry[1] + pastry[2]) + order[2] * (bun[0] + bun[1] + bun[2]) + order[3] * (biscuit[0] + biscuit[1] + biscuit[2])) * pastry[3] * bun[3] * biscuit[3] for order in subscriptions for pastry in pastries for bun in buns for biscuit in biscuits)


def generate(seed, n):
    """Model an order book and three independent histories of production runs."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 subscriptions")
    state = 1 + seed % 2147483646

    def pick(limit):
        nonlocal state
        state = (16807 * state) % 2147483647
        return state % limit

    def subscription():
        boxes = (1, 1, 1, 1, 2, 3, 6)[pick(7)]
        portions = 1 + pick(3)
        return boxes, 2 * portions, portions + pick(3), 2 * (portions + pick(3))

    def pastry_run():
        large = pick(2)
        return (3 + large + pick(3), 12 + 4 * large + pick(5),
                (0, 0, 2, 4)[pick(4)], (12 - 4 * large) * (2 + pick(5)))

    def bun_run():
        swirl = pick(3)
        return (5 + pick(5), 3 * swirl, (1 + pick(3)) if swirl else 0,
                (16 - 2 * swirl) * (2 + pick(6)))

    def biscuit_run():
        filled = pick(2)
        return (5 + 2 * filled + pick(4), filled * (2 + pick(3)),
                pick(3), (30 - 6 * filled) * (2 + pick(5)))

    return {
        "subscriptions": tuple(subscription() for _ in range(n)),
        "pastries": tuple(pastry_run() for _ in range((n + 3) // 4)),
        "buns": tuple(bun_run() for _ in range((n + 5) // 6)),
        "biscuits": tuple(biscuit_run() for _ in range((n + 7) // 8)),
    }
