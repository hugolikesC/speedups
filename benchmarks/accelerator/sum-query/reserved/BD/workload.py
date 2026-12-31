"""Staff time across candidate drink and snack assignments at a cafe."""


SOURCE = "sum(drink[1] * pour[2] + drink[2] * pour[3] + drink[3] + plate[2] + plate[3] * snack[1] + snack[2] * snack[3] for drink in drinks for pour in drink_rates if pour[0] == drink[0] for plate in snack_rates if plate[1] != pour[1] for snack in snacks if snack[0] == plate[0])"


def direct(data):
    drinks = data["drinks"]
    drink_rates = data["drink_rates"]
    snack_rates = data["snack_rates"]
    snacks = data["snacks"]
    return sum(drink[1] * pour[2] + drink[2] * pour[3] + drink[3]
               + plate[2] + plate[3] * snack[1] + snack[2] * snack[3]
               for drink in drinks
               for pour in drink_rates if pour[0] == drink[0]
               for plate in snack_rates if plate[1] != pour[1]
               for snack in snacks if snack[0] == plate[0])


def generate(seed, n):
    """Build two order queues and recipe qualifications for four staff."""
    cursor = 1 + seed % 2147483646

    def draw(bound):
        nonlocal cursor
        cursor = cursor * 48271 % 2147483647
        return cursor % bound

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    recipes = (n + 2) // 3
    base, extra = divmod(n, recipes)
    drink_rates = []
    snack_rates = []
    for recipe in range(recipes):
        trained = base + (recipe < extra)
        brew = 18 + draw(55)
        prep = 8 + draw(30)
        for worker in shuffled([1, 2, 3, 4])[:trained]:
            regular = brew + draw(9)
            drink_rates.append((recipe, worker, regular, regular + 4 + draw(10)))
        for worker in shuffled([1, 2, 3, 4])[:trained]:
            snack_rates.append((recipe, worker, 5 + draw(12), prep + draw(9)))

    drinks = []
    snacks = []
    for i in range(n):
        # Every offered recipe gets one order before repeat demand.
        beverage = i if i < recipes else draw(recipes)
        food = i if i < recipes else draw(recipes)
        cups = 1 + draw(4)
        large = draw(cups + 1)
        drinks.append((beverage, cups - large, large, 3 + draw(12)))
        portions = 1 + draw(5)
        snacks.append((food, portions, 1 + draw(portions), 2 + draw(6)))

    return {
        "drinks": shuffled(drinks),
        "drink_rates": shuffled(drink_rates),
        "snack_rates": shuffled(snack_rates),
        "snacks": shuffled(snacks),
    }
