"""Replay a wholesaler's book orders with either of two carton sizes."""

from random import Random


def _order(rng):
    # Each title has a packing limit for each carton, set before pricing.
    light, heavy, small, large = rng.choice((
        (160, 340, 20, 32),
        (350, 650, 12, 18),
        (660, 1050, 7, 11),
    ))
    copies = rng.choice((6, 12, 24, 36, rng.randint(1, 72)))
    small_count = (copies + small - 1) // small
    large_count = (copies + large - 1) // large
    return copies, rng.randint(light, heavy), small_count, large_count


def _district(rng):
    band = rng.randint(1, 6)
    small_fee = 125 + 30 * band + rng.randint(0, 45)
    large_fee = small_fee + rng.randint(40, 95)
    per_kg = 10 + 8 * band + rng.randint(0, 10)
    deliveries = rng.randint(1, 12 * (7 - band))
    return small_fee, large_fee, per_kg, deliveries


def _quote(rng):
    # Each bid prices both sizes using the same grade of board.
    tare = rng.randint(190, 280)
    price = tare // 4 + rng.randint(5, 25)
    return tare, tare + rng.randint(95, 180), price, price + rng.randint(22, 49)


def _expression():
    copies, unit_g, small_n, large_n = (("col", 0, k) for k in range(4))
    small_fee, large_fee, rate, frequency = (("col", 1, k) for k in range(4))
    small_g, large_g, small_price, large_price = (("col", 2, k) for k in range(4))
    payload = ("*", copies, unit_g)

    def invoice(count, fee, tare, price):
        fixed = ("*", 1000, ("*", count, ("+", fee, price)))
        gross = ("+", payload, ("*", count, tare))
        return "+", fixed, ("*", rate, gross)

    current = invoice(small_n, small_fee, small_g, small_price)
    proposal = invoice(large_n, large_fee, large_g, large_price)
    return "*", frequency, ("-", proposal, current)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")
    rng = Random(seed)
    orders = tuple(_order(rng) for _ in range(n))
    districts = tuple(_district(rng) for _ in range((n + 3) // 4))
    quotes = tuple(_quote(rng) for _ in range((n + 31) // 32))
    return (orders, districts, quotes), _expression()
