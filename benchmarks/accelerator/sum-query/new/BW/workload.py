"""Quoting the savings from sending several parcels in one outer carton."""


SOURCE = "sum(bundle[2] - carton[2] - tariff[0] - (bundle[1] + carton[3]) * tariff[1] - bundle[0] * (bundle[3] + tariff[3]) for bundle in bundles for carton in cartons if carton[1] >= bundle[1] for tariff in tariffs if tariff[2] == carton[0])"


def direct(data):
    bundles = data["bundles"]
    cartons = data["cartons"]
    tariffs = data["tariffs"]
    return sum(
        bundle[2] - carton[2] - tariff[0] - (bundle[1] + carton[3]) * tariff[1]
        - bundle[0] * (bundle[3] + tariff[3])
        for bundle in bundles
        for carton in cartons if carton[1] >= bundle[1]
        for tariff in tariffs if tariff[2] == carton[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 parcel bundles")
    state = seed % 2147483646 + 1

    def draw(low, high):
        # Keep the synthetic catalogue reproducible with integer arithmetic.
        nonlocal state
        state = state * 48271 % 2147483647
        return low + state * (high - low + 1) // 2147483647

    bundles = []
    for i in range(n):
        # Four merchandise categories, from small accessories to bulk orders.
        category = i % 4
        pieces = draw(2, 3 + 2 * category)
        mass = sum(draw(2, 6 + 4 * category) for _ in range(pieces))
        separate = pieces * draw(260, 450) + mass * draw(3, 10)
        padding = draw(5, 18) + 4 * category
        bundles.append((pieces, mass, separate, padding))

    cartons = []
    for i in range((n + 1) // 2):
        band = i % 3
        low, high = ((20, 45), (60, 90), (110, 180))[band]
        capacity = draw(low, high)
        price = draw(45, 85) + capacity
        tare = draw(1, 3) + capacity // 30
        cartons.append((band, capacity, price, tare))

    tariffs = []
    for i in range((n + 2) // 3):
        band = i % 3
        booking = draw(340, 530) + 160 * band
        per_unit = draw(3, 9)
        handling = draw(15, 60)
        tariffs.append((booking, per_unit, band, handling))
    return {"bundles": tuple(bundles), "cartons": tuple(cartons), "tariffs": tuple(tariffs)}
