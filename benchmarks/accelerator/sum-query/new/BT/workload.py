"""Linen service margins across compatible laundry programs and cost scenarios."""

from math import isqrt


SOURCE = "sum(order[3] * (1000000 * (order[2] - tariff[3] - dry[3] - tariff[2] * (order[0] + order[1])) - 1000 * wash[1] * tariff[1] - tariff[0] * (1000 * (wash[0] + dry[0] + dry[2] * (order[0] + order[1])) + dry[1] * (wash[2] * order[0] + wash[3] * order[1]))) for order in orders for wash in washers for dry in dryers for tariff in tariffs)"


def direct(data):
    orders = data["orders"]
    washers = data["washers"]
    dryers = data["dryers"]
    tariffs = data["tariffs"]
    return sum(
        order[3] * (
            1000000 * (order[2] - tariff[3] - dry[3] - tariff[2] * (order[0] + order[1]))
            - 1000 * wash[1] * tariff[1]
            - tariff[0] * (
                1000 * (wash[0] + dry[0] + dry[2] * (order[0] + order[1]))
                + dry[1] * (wash[2] * order[0] + wash[3] * order[1])
            )
        )
        for order in orders
        for wash in washers
        for dry in dryers
        for tariff in tariffs
    )


def generate(seed, n):
    """Produce a book of orders and independent equipment and price options."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 orders")
    state = 1 + seed % 2147483646

    def draw(bound):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % bound

    def order():
        kg = 8 + draw(9)
        towels = draw(kg + 1)
        sheets = kg - towels
        fee = kg * (60 + draw(56)) + 12 * towels
        return towels, sheets, fee, 1 + draw(12)

    def wash():
        heat, spin = draw(4), draw(6)
        energy = 1050 + 390 * heat + 60 * spin + 50 * draw(5)
        litres = 80 + 12 * heat + 5 * draw(8)
        # Grams of residual water per dry kilogram of towels and sheets.
        return energy, litres, 790 - 60 * spin, 530 - 40 * spin

    def dry():
        recovery = draw(5)
        warmup = 420 - 35 * recovery + 20 * draw(6)
        evaporation = 1350 - 125 * recovery + 25 * draw(5)
        return warmup, evaporation, 12 + draw(26), 16 + 8 * recovery + draw(11)

    def tariff():
        region = draw(5)
        electricity = 14 + 4 * region + draw(9)
        water = 230 + 50 * region + draw(101)
        return electricity, water, 4 + draw(9), 180 + 45 * region + draw(141)

    options = 1 + isqrt(n - 1)
    return {
        "orders": tuple(order() for _ in range(n)),
        "washers": tuple(wash() for _ in range((options + 1) // 2)),
        "dryers": tuple(dry() for _ in range((options + 2) // 3)),
        "tariffs": tuple(tariff() for _ in range(options)),
    }
