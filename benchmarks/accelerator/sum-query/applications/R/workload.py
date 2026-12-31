"""Weighted monthly contribution across cafeteria meal subscriptions."""

SOURCE = "sum((20 * (entree[0] + side[0] + drink[0]) - (entree[1] + side[1] + drink[1]) - (entree[2] + side[2] + drink[2]) - 300) * entree[3] * side[3] * drink[3] for entree in entrees for side in sides for drink in drinks)"


def direct(data):
    entrees = data["entrees"]
    sides = data["sides"]
    drinks = data["drinks"]
    return sum(
        (20 * (entree[0] + side[0] + drink[0])
         - (entree[1] + side[1] + drink[1])
         - (entree[2] + side[2] + drink[2]) - 300)
        * entree[3] * side[3] * drink[3]
        for entree in entrees
        for side in sides
        for drink in drinks
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 main course plans")

    # Explicit integer recurrence to keep the same inputs across interpreters.
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    def plans(size, prices, food, prep):
        rows = []
        for _ in range(size):
            specials = draw(21)
            standard = 20 - specials
            tier = specials // 7
            daily = prices[tier]
            # Ingredient prices vary per serving. Preparation minutes
            # describe a monthly portion's share of batch kitchen work.
            ingredients = standard * food[0] + specials * food[1] + 10 * (draw(21) - 10)
            minutes = (standard * prep[0] + specials * prep[1] + 10) // 20 + draw(4)
            votes = 1 + draw(24 - 4 * tier)
            rows.append((daily, ingredients, 40 * minutes, votes))
        return tuple(rows)

    return {
        "entrees": plans(n, (385, 435, 490), (195, 380), (40, 60)),
        "sides": plans((n + 1) // 2, (115, 135, 155), (60, 105), (14, 23)),
        "drinks": plans((n + 3) // 4, (75, 90, 110), (35, 86), (5, 12)),
    }
